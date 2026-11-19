from flask import render_template, request, redirect, session, flash, url_for, Blueprint
from functools import wraps
from dotenv import load_dotenv
import os
from extensions import oauth
from database.db import connect_database # Connect database
from datetime import datetime
import bcrypt
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
import requests

auth = Blueprint("auth", __name__)
auth.secret_key = os.environ["SESSION_KEY"]
load_dotenv()

serializer = URLSafeTimedSerializer(
    auth.secret_key
)

# Adding google as oath provider
google = oauth.register(
    name="google",
    client_id=os.environ["GOOGLE_CLIENT_ID"],
    client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={
        "scope": "openid email profile"
    }
)

 
def send_verification_email(user_email, ver_link):
    url = "https://api.brevo.com/v3/smtp/email"
    headers = {
        "accept": "application/json",
        "api-key": os.environ["BREVO_API_KEY"],
        "content-type": "application/json"
    }

    payload = {
        "sender": {
            "name": "Job Matcher",
            "email": "preomaxim76@gmail.com"
        },
        "to": [
            {"email": user_email}
        ],
        "subject": "Verify your email for Job Matcher",
        "htmlContent": f'<p>Hello! This is Job Matcher. If it was you, please follow this link <a href="{ver_link}">Verify Email</a> to verify your email.</p>'
    }

    response = requests.post(url, json=payload, headers=headers)
    print("Status Code:", response.status_code)
    print("Brevo Response:", response.text)
    return response.status_code == 201

def password_is_valid(password, confirmation):
    if len(password) < 6:
        return "Password's length is less than 6."

    if len(password) > 18:
        return "Password's length is more than 18."

    if password.isalpha():
        return "Password should have at least 1 digit."

    if password != confirmation:
        return "Passwords do not match."

    return True

@auth.route("/login", methods=["POST", "GET"])
def login():
    # Got data from the form, submitted by the user in /login
    if request.method == "POST":
        action = request.form.get("action")
        # If logged in without google, traditionally
        if not action:
            email, password = request.form.get("email"), request.form.get("password")

            conn = connect_database("database.db")
            c = conn.cursor()
            
            db_password = c.execute("SELECT password FROM users WHERE email = ?", (email, )).fetchone()
            # If no such user at all
            if not db_password:
                flash("Incorrect email or password.", "error")
                conn.close()
                return redirect("/login")
            
            # If user registered using google (didn't create password)
            if not db_password["password"]:
                flash("This account has been registered via google. Please log in using google.", "error")
                conn.close()
                return redirect("/login")

            # Get the password from the list [password]
            db_password = db_password[0]
            
            # Checking if passwords match
            if not bcrypt.checkpw(password.encode("utf-8"), db_password):
                flash("Incorrect email or password.", "error")
                conn.close()
                return redirect("/login")
            
            # Adding user_id to session
            session["user_id"] = c.execute("SELECT user_id FROM users WHERE email = ?", (email, )).fetchone()[0]
            session["username"] = c.execute("SELECT username FROM users WHERE email = ?", (email, )).fetchone()[0]
            
            conn.close()

            return redirect("/")
        
        # If logged in with google 
        return google.authorize_redirect("http://127.0.0.1:5000/auth/google/callback") # Special url - created at google cloud console
    
    else:
        return render_template("login.html")

@auth.route("/auth/google/callback")
# Redirected to "http://127.0.0.1:5000/auth/google/callback"
def google_callback():
    time = datetime.now()
    # Gives google code in exchange for token
    try:
        token = google.authorize_access_token()
    except:
        return redirect("/landing_page")
    user = token["userinfo"]    

    conn = connect_database("database.db")
    c = conn.cursor()

    db_user_id = c.execute("SELECT user_id FROM users WHERE email = ?", (user["email"], )).fetchone()
    # Check if user has registered, using email and password with that email
    if db_user_id:
        session["user_id"] = db_user_id[0]
        conn.close()
        flash("You have successfully logged in!", "success")
        return redirect("/")

    # if Google's own id for user is in our database - get data
    user_info = c.execute("SELECT * FROM users WHERE google_id = ?", (user["sub"], )).fetchone()

    # User is already registered
    if user_info:
        session["user_id"] = user_info["user_id"]
        flash("You have successfully logged in!", "success")
        
    # User has to be added
    else:
        # Avatar photo
        with open("static/images/default_profile_avatar.png", "rb") as file:
            raw_image_data = file.read()

        c.execute("INSERT INTO users (email, created_at, username, avatar_photo, avatar_photo_type, avatar_photo_name, google_id) VALUES (?, ?, ?, ?, ?, ?, ?)", (user["email"], time, user["name"], raw_image_data, "png", "default.png", user["sub"]))
        conn.commit()
        
        session["user_id"] = c.execute("SELECT user_id FROM users WHERE email = ?", (user["email"],)).fetchone()[0]
        flash("You have successfully registered!", "success")
        
    conn.close()
    return redirect("/")

@auth.route("/register", methods=["POST", "GET"])
def register():
    # Getting form user filled at /register
    if request.method == "POST":
        time = datetime.now()
        email = request.form.get("email")

        if not email:
            flash("Email is missing.", "error")
            return redirect("/register")
        
        if not email.endswith("@gmail.com"):
            flash("Email is not valid. Please enter a valid one.", "error")
            return redirect("/register")

        # Checking if there already is an account with that email
        conn = connect_database("database.db")
        c = conn.cursor()
        if c.execute("SELECT email FROM users WHERE email = ?", (email, )).fetchall():
            flash("This email is linked to an existing account. Please log in with it.", "error")
            conn.close()
            return redirect("/login")

        if c.execute("SELECT email FROM users_waiting_for_verification WHERE email = ?", (email, )).fetchall():
            flash("This email is in the proccess of verification. Please follow the link in your inbox.", "error")
            conn.close()
            return redirect("/login")

        username = request.form.get("username")
        if not username:
            flash("Username is missing.", "error")
            return redirect("/register")
        # Username should have some alphabetic character and should be < 19 but > 2
        if username.isdigit() or not (2 < len(username) < 19):
            flash("Please enter a valid username!", "error")
            return redirect("/register")

        password = request.form.get("password")
        if not password:
            flash("Password is missing.", "error")
            return redirect("/register")
        
        confirmation = request.form.get("password_confirmation")
        if not confirmation:
            flash("Password confirmation is missing.", "error")
            return redirect("/register")

        is_valid = password_is_valid(password, confirmation)

        if is_valid != True:
            flash(is_valid, "error")
            conn.close()
            return redirect("/register")

        # Hash password to keep it secret in the database
        hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

        # Avatar photo
        with open("static/images/default_profile_avatar.png", "rb") as file:
            raw_image_data = file.read()

        # Insert into waiting table
        c.execute("INSERT INTO users_waiting_for_verification (email, password, created_at, username, avatar_photo, avatar_photo_type, avatar_photo_name) VALUES (?, ?, ?, ?, ?, ?, ?)", (email, hashed_password, time, username, raw_image_data, "png", "default.png"))
        conn.commit()
        conn.close()

        # After saving, check wether email is valid (then we'll delete it if not)
        token = serializer.dumps(email, salt="email_verification")
        
        # Verification url with the whole route (.../verify_email/...)
        verification_url = url_for("auth.verify_email_registration", token=token, _external=True)

        r = send_verification_email(email, verification_url)
        
        print(r)

        flash("Verification link sent. Check your inbox.", "success")

        return redirect("/login")

    else:
        return render_template("register.html")

@auth.route("/verify_email_registration/<token>")
def verify_email_registration(token):
    try:
        # max_age = 1 hour
        # Verifying
        email = serializer.loads(
            token, 
            salt="email_verification",
            max_age=3600
        )

        conn = connect_database("database.db")
        c = conn.cursor()
        users = c.execute("SELECT * FROM users_waiting_for_verification WHERE email = ?", (email, )).fetchall()
        if not users:
            flash("Link has expired or is invalid.", "error")
            conn.close()
            return redirect("/register")
        if len(users) > 1:
            flash("Please use the first link we sent you.", "error")
            conn.close()
            return redirect("/register")
        
        # Adding user to the users (verified) table
        user_data = users[0]
        c.execute("INSERT INTO users (email, password, created_at, username, avatar_photo, avatar_photo_type, avatar_photo_name) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user_data["email"], user_data["password"], user_data["created_at"], user_data["username"], user_data["avatar_photo"], user_data["avatar_photo_type"], user_data["avatar_photo_name"]))

        conn.commit()

        c.execute("DELETE FROM users_waiting_for_verification WHERE email = ?", (email, ))
        conn.commit()

        session["user_id"] = c.execute("SELECT user_id FROM users WHERE email = ?", (email, )).fetchone()[0]

        conn.close()

        flash("You have successfully registered!", "success")

        return redirect("/")
    except SignatureExpired:
        flash("Link has expired!", "error")
        return redirect("/register")

    except BadSignature:
        flash("Link is invalid.", "error")
        return redirect("/register")



@auth.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email")

        conn = connect_database("database.db")
        c = conn.cursor()

        if not c.execute("SELECT * FROM users WHERE email = ?", (email, )).fetchone():
            flash("This email is not linked to any existing account.", "error")
            conn.close()
            return redirect("/forgot_password")

        conn.close()

        # Creating a safe token 
        token = serializer.dumps(email, salt="reset-password")

        # Verification link that we'll put in an email
        verification_link = url_for("auth.verify_email_password", token=token, _external=True)

        r = send_verification_email(email, verification_link)

        print(r)

        flash("Verification link sent. Please check your inbox.", "success")
        return redirect("/forgot_password")

    else:
        return render_template("forgot_password.html")


@auth.route("/verify_email/<token>")
def verify_email_password(token):
    try: 
        email = serializer.loads(
            token, 
            salt="reset-password",
            max_age=3600
        )

        session["email"] = email

        return redirect("/reset_password")
    except:
        flash("Link expired or invalid.", "error")
        return redirect("/forgot_password")

@auth.route("/reset_password", methods=["POST", "GET"])
def reset_password():
    if request.method == "POST":
        if "email" in session:
            password = request.form.get("password")
            confirmation = request.form.get("confirmation")
            is_valid = password_is_valid(password, confirmation)

            if is_valid != True:
                flash(is_valid, "error")
                return redirect("/reset_password")

            hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

            conn = connect_database("database.db")
            c = conn.cursor()

            c.execute("UPDATE users SET password = ? WHERE email = ?", (hashed_password, session["email"]))
            conn.commit()
            conn.close()

            del session["email"]

            flash("You have successfully changed your password!", "success")
            return redirect("/")

        else:
            flash("Unauthorized. Please use the link in the email.", "error")
            return redirect("/forgot_password")

    else:
        return render_template("reset_password.html")