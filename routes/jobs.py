from flask import Blueprint, request, render_template, redirect, session, flash
from extensions import login_required
from services.matching import LOCATIONS, CURRENCIES

jobs = Blueprint("jobs", __name__)

@jobs.route("/jobs", methods=["POST", "GET"])
@login_required
def jobs_page():
    if request.method == "POST":
        job_category = request.form.get("job_category") # Required
        if not job_category:
            flash("Job Category is required to proceed.", "error")
            return redirect("/jobs")
        skills = request.form.get("skills") # Not Required
        if not skills:
            skills = None

        contract_type = request.form.get("contract_type") # Required
        if not contract_type:
            flash("Contract Type is required to proceed.", "error")
            return redirect("/jobs")
        if contract_type not in ["Any", "Full-Time", "Part-Time"]:
            flash("Contract Type value is incorrect.", "error")
            return redirect("/jobs")
        
        company = request.form.get("company") # Not Required
        if not company:
            company = None

        location = request.form.get("location") # Required
        if not location:
            flash("Location is required to proceed.", "error")
            return redirect("/jobs")
        elif location not in LOCATIONS:
            flash("Location is not available. Please enter a valid one.", "error")
            return redirect("/jobs")

        min_salary = request.form.get("min_salary") # Not Required
        if not min_salary: 
            min_salary = None
            currency = None
            time_period = None
        else:
            currency = request.form.get("currency") # Required if min salary is not None
            if not currency:
                flash("Currency is required to proceed.", "error")
                return redirect("/jobs")
            if currency not in CURRENCIES:
                flash("Currency is invalid.", "error")
                return redirect("/jobs")

            time_period = request.form.get("time_period") # Required if min salary is not None
            if not time_period:
                flash("Time period is required to proceed.", "error")
                return redirect("/jobs")

        # FOR DEBUGGING
        print("Job Category:", job_category)
        print("Skills:", skills)
        print("Contract Type:", contract_type)
        print("Company:", company)
        print("Location:", location)
        print("Min Salary:", min_salary)
        print("Currency:", currency)
        print("Time Period:", time_period)

        return redirect("/jobs") 
    else:
        return render_template("find_jobs.html", show_nav=True, show_groq=True, locations=LOCATIONS)

@jobs.route("/saved_jobs")
@login_required
def saved_jobs():
    # TODO
    return render_template("saved_jobs.html", show_nav=True, show_groq=True)

