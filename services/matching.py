import requests
from os import environ
from dotenv import load_dotenv
from database.db import connect_database
from flask import session

load_dotenv()

# Supported by Adzuna
LOCATIONS = {
    "Australia": "au",
    "Austria": "at",
    "Belgium": "be",
    "Brazil": "br",
    "Canada": "ca",
    "France": "fr",
    "Germany": "de",
    "India": "in",
    "Italy": "it",
    "Mexico": "mx",
    "Netherlands": "nl",
    "New Zealand": "nz",
    "Poland": "pl",
    "Singapore": "sg",
    "South Africa": "za",
    "Spain": "es",
    "Switzerland": "ch",
    "United Kingdom": "gb",
    "United States": "us",
}

CURRENCIES = {
    "gb": "GBP",
    "us": "USD",
    "de": "EUR",
    "fr": "EUR",
    "at": "EUR",
    "ca": "CAD",
    "au": "AUD",
    "in": "INR",
    "br": "BRL",
    "pl": "PLN",
}


# Got API key and app id from .env file
ADZUNA_API_KEY = environ["ADZUNA_API_KEY"]
ADZUNA_APPLICATION_ID = environ["ADZUNA_APPLICATION_ID"]

# Function to get suggestions for preferences (stored in preferences table)
def get_ads_for_preferences():
    conn = connect_database("database.db")
    c = conn.cursor()

    preferences = c.execute("SELECT * FROM preferences WHERE user_id = ?", (session['user_id'],)).fetchone()

    if not preferences:
        return None

    job_category = preferences["job_category"]
    skills = preferences["skills"]
    contract_type = preferences["contract_type"]
    company = preferences["company"]
    location = preferences["location"]
    min_salary = preferences["min_salary"]
    currency = preferences["currency"]
    salary_time_period = preferences["salary_time_period"]

    country = LOCATIONS[location]
    page = 1

    url = f"https://api.adzuna.com/v1/api/{country}/search/{page}"
    

    parameters = {
        "app_id": ADZUNA_APPLICATION_ID,
        "app_key": ADZUNA_API_KEY,
        "results_per_page": 20,
        "category": job_category,

    }

    if contract_type == "Any":
        contract_type = None
    elif contract_type == "Full-Time":
        parameters["full_time"] = 1
    elif contract_type == "Part-Time":
        parameters["part-time"] = 1

    if skills:
        parameters["what_or"] = skills

    if company:
        parameters["company"] = company

    if min_salary:
        r = requests.get(f"api.frankfurter.dev/v2/rate/{currency}/{CURRENCIES[LOCATIONS[location]]}")
        if r.status_code != 200:
            print(f"Request did not returnn 200. Reason: {r.reason}")
            raise requests.RequestException

        rate = r.json()["rate"]
        print("RATE:", rate)

        adzuna_min_salary = min_salary * rate
        print("CHANGED SALARY AFTER CURRENCY CHANGE:", adzuna_min_salary)

        if salary_time_period == "monthly":
            adzuna_min_salary *= 12

        parameters["salary_min"] = adzuna_min_salary

    # TODO: Call adzuna
    return # TODO: return adzuna output
    
