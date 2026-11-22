from flask import Blueprint, request, render_template, redirect, session, flash
from extensions import login_required
from services.matching import LOCATIONS

jobs = Blueprint("jobs", __name__)

@jobs.route("/jobs", methods=["POST", "GET"])
@login_required
def jobs_page():
    if request.method == "POST":
        job_category = request.form.get("job_category") # Required
        if not job_category:
            flash("Job Category is required to proceed.", "error")
            return redirect("/")
        skills = request.form.get("skills") # Not Required

        contract_type = request.form.get("contract_type") # Required
        if not contract_type:
            flash("Contract Type is required to proceed.", "error")
            return redirect("/")
        if contract_type not in ["Any", "Full-Time", "Part-Time"]:
            flash("Contract Type value is incorrect.", "error")
            return redirect("/")
        job_type = request.form.get("job_type") # Required
        if not job_type:
            flash("Job Type is required to proceed.", "error")
            return redirect("/")
        if job_type not in ["Any", "Online", "Offline", "Hybrid"]:
            flash("Job Type value is invalid.", "error")
            return redirect("/")

        location = request.form.get("location") # Not Required

        expected_salary = request.form.get("salary") # Not Required

        ready_to_move = request.form.get("moving_ability") # Not Required
        return redirect("/jobs") # TODO: add parameters 
    else:
        return render_template("find_jobs.html", show_nav=True, show_groq=True, locations=LOCATIONS)

@jobs.route("/saved_jobs")
@login_required
def saved_jobs():
    # TODO
    return render_template("saved_jobs.html", show_nav=True, show_groq=True)

