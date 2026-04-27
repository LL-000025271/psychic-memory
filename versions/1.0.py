# Version 1.0 Changelog
# 26/03/26
# Imported needed modules
# Set up flaks server and app routes
# Set up database connection function
# Set up module for secret key and password hashing for security

from flask import Flask, render_template, redirect  # module which runs the web server
import sqlite3  # module which connects to database
import secrets  # database which produce a secure key for hashing
from argon2 import PasswordHasher  # module which hashes the password

app = Flask(__name__)
secret_key = secrets.token_urlsafe(32)
ph = PasswordHasher()


# a function to get the db connection and cursor to remove repeating code
def get_db_connection():
    connection = sqlite3.connect("database.db")
    cursor = connection.cursor()
    return connection, cursor


# landing page
@app.route("/")
def index():
    return render_template("index.html")


# about page - in future will pull information on producers
@app.route("/about")
def about():
    return render_template("about.html")


# products page - in future will pull information on products
@app.route("/products")
def products():
    return render_template("products.html")


# individual products page - in future will pull information on product
@app.route("/product/<product_id>")
def product(product_id):
    return render_template("individual_product.html", product_id=product_id)


# basket page - in future will pull information on products in basket
@app.route("/basket")
def basket():
    return render_template("basket.html")


# login page - will be another route for submitting the form
@app.route("/login")
def login():
    return render_template("login.html")


# sign up page - will be another route for submitting the form
@app.route("/sign-up")
def signup():
    return render_template("signup.html")


# log out page - session will be popped
@app.route("/logout")
def logout():
    # pop the session here
    print("Logged out")
    return redirect("/")


# customer dashboard - only accessible when customer logged in
@app.route("/customer-dashboard")
def customer_dashboard():
    return render_template("customer_dashboard.html")


# producer dashboard - only accessible when producer logged in
@app.route("/producer-dashboard")
def producer_dashboard():
    return render_template("producer_dashboard.html")


if __name__ == "__main__":
    app.run(debug=True)