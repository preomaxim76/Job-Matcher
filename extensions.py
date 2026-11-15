from authlib.integrations.flask_client import OAuth
from flask import session, redirect
from functools import wraps

oauth = OAuth()

# Decorator function
def login_required(function):
    @wraps(function)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/landing_page")
        return function(*args, **kwargs)
    return decorated_function
