# Version 1.1 Changelog
# 26/03/26
# Changes from 1.0
# Created customer log in and sign up page
# Password hashing and SQL Injection checking used
# Responsive navbar to weather the user if logged in or not
# User can log out all by using session and cookies


from flask import Flask, render_template, redirect, request, session # module which runs the web server
import sqlite3 # module which connects to database
import secrets # database which produce a secure key for hashing
from argon2 import PasswordHasher # module which hashes the password
from argon2.exceptions import VerifyMismatchError, InvalidHashError

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
ph = PasswordHasher()
banned_characters = ("-", ";", "=")

# a function to get the db connection and cursor to remove repeating code
def get_db_connection():
    connection = sqlite3.connect("database.db")
    cursor = connection.cursor()
    return connection, cursor

def check_for_sqli(user_input):
    for char in user_input:
        if char in banned_characters:
            # returns True if character exists
            return True
    # returns False if characters don't exist
    return False

def get_log_in_status():
    if "customer_id" in session:
        return "customer"
    else:
        return None


# landing page
@app.route("/")
def index():
    log_in = get_log_in_status()
    return render_template("index.html", log_in=log_in)

# about page - in future will pull information on producers
@app.route("/about")
def about():
    log_in = get_log_in_status()
    return render_template("about.html", log_in=log_in)

# products page - in future will pull information on products
@app.route("/products")
def products():
    log_in = get_log_in_status()
    return render_template("products.html", log_in=log_in)

# individual products page - in future will pull information on product
@app.route("/product/<product_id>")
def product(product_id):
    log_in = get_log_in_status()
    return render_template("individual_product.html", product_id=product_id, log_in=log_in)

# basket page - in future will pull information on products in basket
@app.route("/basket")
def basket():
    log_in = get_log_in_status()
    return render_template("basket.html", log_in=log_in)

# login page - will be another route for submitting the form
@app.route("/log-in")
def login():
    log_in = get_log_in_status()
    if log_in == "customer":
        return redirect("/customer-dashboard")
    else:
        return render_template("login.html", log_in=log_in)

@app.route("/log-in", methods=["POST"])
def login_post():
    log_in = get_log_in_status()
    email = request.form.get("email")
    password = request.form.get("password")

    check_email = check_for_sqli(email)
    check_password = check_for_sqli(password)

    if check_email is False and check_password is False:
        connection, cursor = get_db_connection()

        cursor.execute("SELECT * FROM customers WHERE email = ?", (email,))
        user = cursor.fetchall()
        print(user)
        try:
            if len(user) > 0 and ph.verify(user[0][3], password.strip()):
                session["customer_id"] = user[0][0]
                return redirect("/customer-dashboard")
            else:
                return render_template("login.html", message="Invalid Credentials", log_in=log_in)
        except (VerifyMismatchError, InvalidHashError):
            return render_template("login.html", message="Invalid Credentials", log_in=log_in)



# sign up page - will be another route for submitting the form
@app.route("/sign-up")
def signup():
    log_in = get_log_in_status()
    if log_in == "customer":
        return redirect("/customer-dashboard")
    else:
        return render_template("signup.html", message=None, log_in=log_in)

@app.route("/sign-up", methods=["POST"])
def signup_post():
    log_in = get_log_in_status()
    name = request.form.get("name")
    email = request.form.get("email")
    password = request.form.get("password")

    name_check = check_for_sqli(name)
    email_check = check_for_sqli(email)
    password_check =check_for_sqli(password)

    if name_check is False and email_check is False and password_check is False:
        connection, cursor = get_db_connection()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            password TEXT NOT NULL,
            loyalty_points INTEGER NOT NULL,
            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)
            """)

        cursor.execute("SELECT * FROM customers WHERE email = ?", (email,))
        existing_user = cursor.fetchall()
        if len(existing_user) > 0:
            return render_template("signup.html", message="Email already registered")
        else:
            hashed_password = ph.hash(password)
            loyalty_points = 0
            cursor.execute("""
            INSERT INTO customers (name, email, password, loyalty_points) 
            VALUES (?, ?, ?, ?)""", (name, email, hashed_password, loyalty_points))

            cursor.execute("SELECT * FROM customers WHERE email = ?", (email,))
            customer_id = cursor.fetchall()[0][0]

            connection.commit()

            session["customer_id"] = customer_id
            return redirect("/customer-dashboard")
    return render_template("login.html", message="Invalid Credentials", log_in=log_in)


# log out page - session will be popped
@app.route("/logout")
def logout():
    if "customer_id" in session:
        session.pop("customer_id")
    return redirect("/")

# customer dashboard - only accessible when customer logged in
@app.route("/customer-dashboard")
def customer_dashboard():
    if "customer_id" in session:
        return render_template("customer_dashboard.html", log_in="customer")
    else:
        return redirect("/log-in")

# producer dashboard - only accessible when producer logged in
@app.route("/producer-dashboard")
def producer_dashboard():
    return render_template("producer_dashboard.html")

if __name__ == "__main__":
    app.run(debug=True)