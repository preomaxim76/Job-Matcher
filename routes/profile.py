from flask import Blueprint, render_template, request, redirect, session, flash, url_for, Response
from database.db import connect_database
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
import os
import requests
from routes.auth import send_verification_email
from extensions import login_required

profile = Blueprint("profile", __name__)
profile.secret_key = os.environ["SESSION_KEY"]

serializer = URLSafeTimedSerializer(
    profile.secret_key
)

def check_image_type(image_type):
    if image_type in ["image/jpeg", "image/png"]:
        return True
    else:
        return "Not Supported"
    
@profile.route("/get_avatar_image")
@login_required
def get_image():
    conn = connect_database("database.db")
    c = conn.cursor()
    blob_data = c.execute("SELECT avatar_photo FROM users WHERE user_id = ?", (session["user_id"],)).fetchone()[0]
    file_type = c.execute("SELECT avatar_photo_type FROM users WHERE user_id = ?", (session["user_id"],)).fetchone()[0]
    conn.close()
    return Response(blob_data, mimetype=file_type)  

def get_avatar_name():
    conn = connect_database("database.db")
    c = conn.cursor()

    name = c.execute("SELECT avatar_photo_name FROM users WHERE user_id = ?", (session["user_id"],)).fetchone()[0]
    conn.close()

    return name

@profile.route("/verify_email_change/<token>")
@login_required
def verify_email_change(token):
    try:
        email = serializer.loads(
                token,
                salt="email-verification-change",
                max_age=3600
            )

        
        flash("Your email has been successfully changed!", "success")

        conn = connect_database("database.db")
        c = conn.cursor()

        c.execute("UPDATE users SET email = ? WHERE user_id = ?", (email, session["user_id"])) # Change email 
        conn.commit()
        conn.close()

        session["email"] = email

        return redirect("/settings")
    
    except SignatureExpired:
        flash("Verification link has expired!", "error")

        return redirect("/settings")

    except BadSignature:
        flash("Verification link is invalid!", "error")

        return redirect("/settings")

@profile.route("/settings")
@login_required
def settings():
    conn = connect_database("database.db")
    c = conn.cursor()
    username = c.execute("SELECT username FROM users WHERE user_id = ?", (session["user_id"], )).fetchone()[0]
    email = c.execute("SELECT email FROM users WHERE user_id = ?", (session["user_id"], )).fetchone()[0]
    conn.close()
    return render_template("settings.html", show_nav=True, avatar_name=get_avatar_name(), username=username, email_address=email)

@profile.route("/logout", methods=["POST"])
@login_required
def logout():
    button_value = request.form.get("logout_answer")

    if button_value == "no_log_out":
        return redirect("/settings")

    del session["user_id"]
    
    return redirect("/landing_page")

@profile.route("/change_profile_info", methods=["POST"])
@login_required
def change_profile_info():
    username = request.form.get("username")
    email = request.form.get("email")
    avatar = request.files.get("avatar_photo")

    conn = connect_database("database.db")
    c = conn.cursor()

    # Change username
    if username:
        if username.isdigit() or not (2 < len(username) < 19):
            flash("Please enter a valid username!", "error")
            conn.close()
            return redirect("/settings")
        
        c.execute("UPDATE users SET username = ? WHERE user_id = ?", (username, session["user_id"]))
        session["username"] = username
        conn.commit()

        flash("Your username has been changed!", "success")

    # Change or add an avatar
    if avatar:
        file_type = avatar.content_type
        file_name = avatar.filename

        if file_type.startswith("image/"):
            image_type = check_image_type(file_type)
            if image_type == "Not Supported":
                flash("Image type is not supported. Supported: png, jpeg.", "error")

            else:
                # Save image to db
                conn = connect_database("database.db")
                c = conn.cursor()

                blob_data = avatar.read()

                c.execute("UPDATE users SET avatar_photo = ?, avatar_photo_type = ?, avatar_photo_name = ? WHERE user_id = ?", (blob_data, file_type, file_name, session["user_id"]))
                conn.commit()

                flash("Your avatar has been saved!", "success")
        else:
            flash("File type should be image!", "error")    
    
    # Change email
    if email:
        google_id = c.execute("SELECT google_id FROM users WHERE user_id = ?", (session["user_id"],)).fetchone()[0]

        if google_id:
            flash("Email can't be changed, because you've registered with google.", "error")
            return redirect("/settings")

        if not email.endswith("@gmail.com"):
            flash("Email is not valid. Please enter a valid one.", "error")
            conn.close()
            return redirect("/settings")

        # Check if that email is already in use
        if c.execute("SELECT email FROM users WHERE email = ?", (email, )).fetchall() != []:
            flash("This email is linked to an existing account.", "error")
            conn.close()
            return redirect("/settings")

        token = serializer.dumps(email, salt="email-verification-change")
                
        # Verification url with the whole route (.../verify_email_change/...)
        verification_url = url_for("profile.verify_email_change", token=token, _external=True)
        flash("Verification link has been sent. Please check your inbox.", "success")
        r = send_verification_email(email, verification_url)

        print(r)

    conn.close()
    print(request.files)

    
    return redirect("/settings")