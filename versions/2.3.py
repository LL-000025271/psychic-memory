# Version 2.3 Changelog
# 27/03/26
# Changes from 2.2
# Added logic for basket page including loading items, adding items and removing items
# Added logic for checkout page (only bringing the checkout page up not the form entry yet)

from flask import Flask, render_template, redirect, request, session # module which runs the web server
from flask_shoppingcart import FlaskShoppingCart # module which handles the cart system
import sqlite3 # module which connects to database
import secrets # database which produce a secure key for hashing
from argon2 import PasswordHasher # module which hashes the password
from argon2.exceptions import VerifyMismatchError, InvalidHashError

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
shopping_basket = FlaskShoppingCart(app)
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
    elif "producer_id" in session:
        return "producer"
    else:
        return None

def get_basket_data():
    basket_data = shopping_basket.get_cart()

    connection, cursor = get_db_connection()

    basket_items = []
    total = 0

    for product_id, item in basket_data.items():
        cursor.execute(
            "SELECT * FROM products WHERE product_id = ?",
            (product_id,)
        )
        product = cursor.fetchone()

        if not product:
            continue

        quantity = item['quantity']
        price = product[4]  # price column
        subtotal = price * quantity
        total += subtotal

        total = round(total, 2)
        total = f"{total:.2f}"
        subtotal = round(subtotal, 2)

        basket_items.append({
            "id": product[0],
            "name": product[2],
            "description": product[3],
            "price": f"{price:.2f}",
            "quantity": quantity,
            "subtotal": f"{subtotal:.2f}"
        })

    connection.close()

    return total, basket_items

def get_customer():
    connection, cursor = get_db_connection()

    cursor.execute("SELECT * FROM customers WHERE customer_id = ?", (session['customer_id'],))
    customer = cursor.fetchone()
    connection.close()

    return customer


# landing page
@app.route("/")
def index():
    log_in = get_log_in_status()

    connection, cursor = get_db_connection()
    cursor.execute("SELECT * FROM products")
    all_products = cursor.fetchall()
    connection.close()
    product_list = [all_products[0], all_products[1], all_products[2], all_products[3]]

    return render_template("index.html", log_in=log_in, products=product_list)

@app.route("/product-search", methods=["POST"])
def product_search():
    log_in = get_log_in_status()
    search = request.form.get("product-search")
    connection, cursor = get_db_connection()

    cursor.execute("SELECT * FROM products WHERE name LIKE ?", (search,))
    all_products = cursor.fetchall()
    connection.close()

    return render_template("products.html", products=all_products, log_in=log_in, search=True,
                           user_search=search)

# about page - in future will pull information on producers
@app.route("/about")
def about():
    log_in = get_log_in_status()

    connection, cursor = get_db_connection()

    cursor.execute("SELECT * FROM producers")
    all_producers = cursor.fetchall()
    connection.close()
    return render_template("about.html", log_in=log_in, producers=all_producers)

# products page - in future will pull information on products
@app.route("/products")
def products():
    log_in = get_log_in_status()
    connection, cursor = get_db_connection()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER NOT NULL PRIMARY KEY,
    producer_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    price FLOAT NOT NULL,
    stock_count INTEGER NOT NULL)
    """)

    cursor.execute("SELECT * FROM products")
    all_products = cursor.fetchall()
    connection.close()

    return render_template("products.html", log_in=log_in, products=all_products, search=False)

# individual products page - in future will pull information on product
@app.route("/product/<product_id>")
def product(product_id):
    log_in = get_log_in_status()
    connection, cursor = get_db_connection()

    cursor.execute("SELECT * FROM products WHERE product_id = ?", (product_id,))
    chosen_product = cursor.fetchone()

    cursor.execute("SELECT * FROM producers WHERE producer_id = ?", (chosen_product[1],))
    chosen_producer = cursor.fetchone()
    connection.close()

    return render_template("individual_product.html", product=chosen_product,
                           producer=chosen_producer, log_in=log_in)

# basket page - in future will pull information on products in basket
@app.route("/basket")
def basket():
    log_in = get_log_in_status()
    total, basket_items = get_basket_data()

    return render_template("basket.html",log_in=log_in, basket=basket_items, total=total)

# add to basket section
@app.route("/add-to-basket/<product_id>")
def add_to_basket(product_id):
    shopping_basket.add(product_id, quantity=1)
    return redirect("/basket")

# subtract from basket section
@app.route("/subtract-from-basket/<product_id>")
def subtract_from_basket(product_id):
    shopping_basket.subtract(product_id, quantity=1)
    return redirect("/basket")

@app.route("/checkout")
def checkout():
    log_in = get_log_in_status()
    if log_in == "customer":
        total, basket_items = get_basket_data()
        customer = get_customer()
        return render_template("checkout.html", log_in=log_in, basket=basket_items, total=total,
                               customer=customer)
    return redirect("/log-in")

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
    form_type = request.form.get("form_type")

    check_email = check_for_sqli(email)
    check_password = check_for_sqli(password)

    if check_email is False and check_password is False:

        connection, cursor = get_db_connection()

        if form_type == "customer":
            cursor.execute("SELECT * FROM customers WHERE email = ?", (email,))
            user = cursor.fetchone()
            connection.close()
            try:
                if user and ph.verify(user[3], password.strip()):

                    session["customer_id"] = user[0]
                    return redirect("/customer-dashboard")
                else:

                    return render_template("login.html", message="Invalid Credentials", log_in=log_in)
            except (VerifyMismatchError, InvalidHashError):
                return render_template("login.html", message="Invalid Credentials", log_in=log_in)
        elif form_type == "producer":
            cursor.execute("SELECT * FROM producers WHERE email = ?", (email,))
            user = cursor.fetchone()
            connection.close()
            try:
                if user and ph.verify(user[3], password.strip()):
                    session["producer_id"] = user[0]
                    return redirect("/producer-dashboard")
                else:
                    return render_template("login.html", message="Invalid Credentials", log_in=log_in)
            except (VerifyMismatchError, InvalidHashError):
                return render_template("login.html", message="Invalid Credentials", log_in=log_in)
        return render_template("login.html", message="Invalid Credentials", log_in=log_in)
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
    form_type = request.form.get("form_type")
    name = request.form.get("name")
    email = request.form.get("email")
    password = request.form.get("password")
    name_check = check_for_sqli(name)
    email_check = check_for_sqli(email)
    password_check = check_for_sqli(password)

    if name_check is False and email_check is False and password_check is False:
        connection, cursor = get_db_connection()
        if form_type == "customer":
            cursor.execute("""
                           CREATE TABLE IF NOT EXISTS customers
                           (
                               customer_id    INTEGER   NOT NULL PRIMARY KEY AUTOINCREMENT,
                               name           TEXT      NOT NULL,
                               email          TEXT      NOT NULL,
                               password       TEXT      NOT NULL,
                               loyalty_points INTEGER   NOT NULL,
                               created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                           )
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
                connection.close()

                session["customer_id"] = customer_id
                return redirect("/customer-dashboard")
        elif form_type == "producer":
            about = request.form.get("about")
            about_check = check_for_sqli(about)
            if about_check is False:
                cursor.execute("""
                               CREATE TABLE IF NOT EXISTS producers
                               (
                                   producer_id    INTEGER   NOT NULL PRIMARY KEY AUTOINCREMENT,
                                   name           TEXT      NOT NULL,
                                   email          TEXT      NOT NULL,
                                   password       TEXT      NOT NULL,
                                   about          TEXT   NOT NULL,
                                   created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                               )
                               """)

                cursor.execute("SELECT * FROM producers WHERE email = ?", (email,))
                existing_user = cursor.fetchall()
                if len(existing_user) > 0:
                    return render_template("signup.html", message="Email already registered")
                else:
                    hashed_password = ph.hash(password)
                    cursor.execute("""
                                   INSERT INTO producers (name, email, password, about)
                                   VALUES (?, ?, ?, ?)""", (name, email, hashed_password, about))

                    cursor.execute("SELECT * FROM producers WHERE email = ?", (email,))
                    producer_id = cursor.fetchall()[0][0]

                    connection.commit()
                    connection.close()

                    session["producer_id"] = producer_id
                    return redirect("/producer-dashboard")
            return render_template("login.html", message="Invalid Credentials", log_in=log_in)
        return render_template("login.html", message="Invalid Credentials", log_in=log_in)
    return render_template("login.html", message="Invalid Credentials", log_in=log_in)


# log out page - session will be popped
@app.route("/logout")
def logout():
    if "customer_id" in session:
        session.pop("customer_id")
    elif "producer_id" in session:
        session.pop("producer_id")
    return redirect("/")

# customer dashboard - only accessible when customer logged in
@app.route("/customer-dashboard")
def customer_dashboard():
    if "customer_id" in session:
        return render_template("customer_dashboard.html", log_in="customer")
    elif "producer_id" in session:
        return redirect("/producer-dashboard")
    else:
        return redirect("/log-in")

# producer dashboard - only accessible when producer logged in
@app.route("/producer-dashboard")
def producer_dashboard():
    if "customer_id" in session:
        return redirect("/customer-dashboard")
    elif "producer_id" in session:
        return render_template("producer_dashboard.html", log_in="producer")
    else:
        return redirect("/log-in")


if __name__ == "__main__":
    app.run(debug=True)