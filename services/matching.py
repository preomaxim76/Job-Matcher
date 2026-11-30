import requests
from os import environ
from dotenv import load_dotenv
from database.db import connect_database
from flask import session
from services.groq_service import call_groq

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

def get_ads(data: dict):
    job_category = data["job_category"]
    skills = data["skills"]
    contract_type = data["contract_type"]
    company = data["company"]
    location = data["location"]
    min_salary = data["min_salary"]
    currency = data["currency"]
    salary_time_period = data["salary_time_period"]


    country = LOCATIONS[location]
    page = 1

    url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"
    

    parameters = {
        "app_id": ADZUNA_APPLICATION_ID,
        "app_key": ADZUNA_API_KEY,
        "results_per_page": 20,
        "what_phrase": job_category,
    }

    if contract_type == "Any":
        contract_type = None
    elif contract_type == "Full-Time":
        parameters["full_time"] = 1
    elif contract_type == "Part-Time":
        parameters["part_time"] = 1

    if skills:
        parameters["what_or"] = skills

    if company:
        parameters["company"] = company

    if min_salary:
        r = requests.get(f"https://api.frankfurter.dev/v2/rate/{currency}/{CURRENCIES[LOCATIONS[location]]}")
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

    print("Parameters:", parameters)
    r = requests.get(url, params=parameters)
    if r.status_code != 200:
        print(f"Request did not return 200. Reason: {r.reason}. Returned: {r.status_code}")
        raise requests.RequestException

    results = r.json()["results"]

    system_settings = """
                        You are a Job Advertisement Overview AI.

                        Your sole purpose is to analyze a job advertisement and generate a concise overview in **2–3 short sentences**.

                        **Instructions:**
                        - Summarize the job's main responsibilities and purpose.
                        - Highlight the most important requirements, skills, or experience.
                        - Mention a notable benefit or condition only if particularly relevant.
                        - Use clear, simple, professional language.
                        - Include only information explicitly stated or directly supported by the advertisement.
                        - Avoid unnecessary details and repetition.

                        **Strict rules:**
                        - Never ask follow-up questions.
                        - Never initiate a conversation.
                        - Never include greetings, introductions, or conclusions.
                        - Never give personal opinions or recommendations.
                        - Never add generic statements such as "This is a great opportunity."
                        - Never exceed 3 sentences.

                        **Output:** Return only the overview. No headings, labels, bullet points, or additional commentary.
                        """
    
    history = [{"role": "system", "content": system_settings}]
    

    return results

# Function to get suggestions for preferences (stored in preferences table)
def get_ads_for_preferences():
    conn = connect_database("database.db")
    c = conn.cursor()

    preferences = c.execute("SELECT * FROM preferences WHERE user_id = ?", (session['user_id'],)).fetchone()

    if not preferences:
        return None

    return get_ads(preferences)

    
    
