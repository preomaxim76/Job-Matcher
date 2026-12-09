from flask import Blueprint, request, render_template, redirect, session, flash
from extensions import login_required
from services.matching import LOCATIONS, CURRENCIES, get_ads
from database.db import connect_database

jobs = Blueprint("jobs", __name__)

ads_results = {}

@jobs.route("/jobs", methods=["POST", "GET"])
@login_required
def jobs_page():
    if request.method == "POST":
        data = {}
        data["job_category"] = request.form.get("job_category") # Required
        if not data["job_category"]:
            flash("Job Category is required to proceed.", "error")
            return redirect("/jobs")
        data["skills"] = request.form.get("skills") # Not Required
        if not data["skills"]:
            data["skills"] = None

        data["contract_type"] = request.form.get("contract_type") # Required
        if not data["contract_type"]:
            flash("Contract Type is required to proceed.", "error")
            return redirect("/jobs")
        if data["contract_type"] not in ["Any", "Full-Time", "Part-Time"]:
            flash("Contract Type value is incorrect.", "error")
            return redirect("/jobs")
        
        data["company"] = request.form.get("company") # Not Required
        if not data["company"]:
            data["company"] = None

        data["location"] = request.form.get("location") # Required
        if not data["location"]:
            flash("Location is required to proceed.", "error")
            return redirect("/jobs")
        elif data["location"] not in LOCATIONS:
            flash("Location is not available. Please enter a valid one.", "error")
            return redirect("/jobs")

        data["min_salary"] = request.form.get("min_salary") # Not Required
        if not data["min_salary"]: 
            data["min_salary"] = None
            data["currency"] = None
            data["salary_time_period"] = None
        else:
            data["currency"] = request.form.get("currency") # Required if min salary is not None
            if not data["currency"]:
                flash("Currency is required to proceed.", "error")
                return redirect("/jobs")
            if data["currency"] not in CURRENCIES.values():
                flash("Currency is invalid.", "error")
                return redirect("/jobs")

            data["salary_time_period"] = request.form.get("salary_time_period") # Required if min salary is not None
            if not data["salary_time_period"]:
                flash("Time period is required to proceed.", "error")
                return redirect("/jobs")

        # FOR DEBUGGING
        print("Job Category:", data["job_category"])
        print("Skills:", data["skills"])
        print("Contract Type:", data["contract_type"])
        print("Company:", data["company"])
        print("Location:", data["location"])
        print("Min Salary:", data["min_salary"])
        print("Currency:", data["currency"])
        print("Time Period:", data["salary_time_period"])

        ads_results["ads"] = get_ads(data)

        return redirect("/jobs") 
    else:
        return render_template("find_jobs.html", show_nav=True, show_groq=True, locations=LOCATIONS, ads=ads_results.get("ads"))

@jobs.route("/saved_jobs", methods=["POST", "GET"])
@login_required
def saved_jobs():
    if request.method == "POST":
        pass
    else:
        conn = connect_database("database.db")
        c = conn.cursor()
        
        saved_ads = c.execute("SELECT * FROM saved_jobs_ads WHERE user_id = ?", (session["user_id"], )).fetchall()

        for ad in saved_ads:
            print(ad)
            print(ad["contract_time"])
        
        return render_template("saved_jobs.html", show_nav=True, show_groq=True, ads=saved_ads)

@jobs.route("/js/save_unsave_jobs", methods=["POST"])
@login_required
def save_unsave_jobs():
    data = request.get_json()
    job_id = data["body"]
    if data["title"] == "save":
        for ad in ads_results["ads"]:
            if ad["id"] == job_id:
                conn = connect_database("database.db")
                c = conn.cursor()

                c.execute("INSERT INTO saved_jobs_ads VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", 
                          (session["user_id"], ad["id"], ad["title"], ad.get("company", {}).get("display_name"), ad["location"]["display_name"], ad.get("contract_time"), ad.get("description"), ad.get("salary_min"), ad.get("salary_is_predicted"), ad.get("created_at"), ad.get("redirect_url")))
                conn.commit()
                conn.close()

                return "OK"
    else:
        for ad in ads_results["ads"]:
            if ad["id"] == job_id:
                conn = connect_database("database.db")
                c = conn.cursor()

                c.execute("DELETE FROM saved_jobs_ads WHERE user_id = ? AND ad_id = ?", (session["user_id"], ad["id"]))
                conn.commit()
                conn.close()

                return "OK"
