from flask import Flask, render_template, request, redirect, url_for, flash, session, g
import sqlite3
import os
import re
from werkzeug.security import generate_password_hash, check_password_hash


app = Flask(__name__)
app.secret_key = "your-secret-key"


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "users.db")




def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db




@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()




def init_db():
    db = get_db()
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            mobile TEXT UNIQUE,
            gender TEXT
        )
        """
    )
    db.commit()




def setup_database():
    init_db()




with app.app_context():
    setup_database()




def validate_password(password):
    if len(password) < 8 or len(password) > 14:
        return False, "Password must be between 8 and 14 characters."
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r'\d', password):
        return False, "Password must contain at least one number."
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Password must contain at least one special character."
    return True, ""




@app.route("/")
def index():
    return redirect(url_for("login"))




@app.route("/signup", methods=["GET", "POST"])
def signup():
    form_data = {}
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        mobile = request.form.get("mobile", "").strip()
        gender = request.form.get("gender", "").strip()


        form_data = {
            'name': name,
            'email': email,
            'mobile': mobile,
            'gender': gender
        }


        if not name or not email or not password or not confirm:
            flash("Please fill out all required fields.", "warning")
            return render_template("signup.html", form_data=form_data)


        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("signup.html", form_data=form_data)


        # Validate password strength
        valid, msg = validate_password(password)
        if not valid:
            flash(msg, "danger")
            return render_template("signup.html", form_data=form_data)


        db = get_db()
        existing_email = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if existing_email:
            flash("An account with that email already exists.", "danger")
            return render_template("signup.html", form_data=form_data)


        if mobile:
            existing_mobile = db.execute("SELECT * FROM users WHERE mobile = ?", (mobile,)).fetchone()
            if existing_mobile:
                flash("An account with that mobile number already exists.", "danger")
                return render_template("signup.html", form_data=form_data)


        hashed_password = generate_password_hash(password)
        db.execute(
            "INSERT INTO users (name, email, password, mobile, gender) VALUES (?, ?, ?, ?, ?)",
            (name, email, hashed_password, mobile, gender),
        )
        db.commit()
        flash("Signup successful! Redirecting to login page...", "success")
        return render_template("signup.html", redirect=True, form_data={})


    return render_template("signup.html", form_data=form_data)




@app.route("/login", methods=["GET", "POST"])
def login():
    form_data = {}
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")


        form_data = {'email': email}


        if not email or not password:
            flash("Please enter your email and password.", "warning")
            return render_template("login.html", form_data=form_data)


        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            return redirect(url_for("welcome"))


        flash("Invalid email or password.", "danger")
        return render_template("login.html", form_data=form_data)


    return render_template("login.html", form_data=form_data)




@app.route("/welcome")
def welcome():
    user_id = session.get("user_id")
    if not user_id:
        flash("Please log in to continue.", "warning")
        return redirect(url_for("login"))


    db = get_db()
    user = db.execute("SELECT id, name, email, mobile, gender FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        flash("User not found.", "danger")
        return redirect(url_for("login"))


    return render_template("welcome.html", user=user)




@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))




if __name__ == "__main__":
    app.run(debug=True)