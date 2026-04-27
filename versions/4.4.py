# Version 4.4 Changelog
# 02/04/26
# Changes from 4.3
# Add comments
# Add a 404 page


# IMPORTS
from flask import Flask, render_template, redirect, request, session  # module which runs the web server
from flask_shoppingcart import FlaskShoppingCart  # module which handles the cart system
import sqlite3  # module which connects to database
import secrets  # database which produce a secure key for hashing
from argon2 import PasswordHasher  # module which hashes the password
from argon2.exceptions import VerifyMismatchError, InvalidHashError
import os
import math

# VARIABLES
app = Flask(__name__)  # initilises flask web server
app.secret_key = secrets.token_hex(16)  # unique key for sessions to keep them secure
shopping_basket = FlaskShoppingCart(app)  # shopping basket function
ph = PasswordHasher()  # used to has the password to make them unreadable
banned_characters = ("-", ";", "=")  # common characters used in SQL Injections


# a function to get the db connection and cursor to remove repeating code
def get_db_connection():
    connection = sqlite3.connect("database.db")
    cursor = connection.cursor()
    return connection, cursor


# checks if any common SQL characters exist
def check_for_sqli(user_input):
    for char in user_input:
        if char in banned_characters:
            # returns True if character exists
            return True
    # returns False if characters don't exist
    return False


# returns a string with the current log_in
def get_log_in_status():
    if "customer_id" in session:
        return "customer"
    elif "producer_id" in session:
        return "producer"
    else:
        return None


# uses the shopping_basket function and returns the data is the basket (product_id and quantity) as well as the total
# for each item and the total for the entire basket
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
        subtotal = float(price) * float(quantity)
        total = float(total) + subtotal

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


# returns the quantity of items in the basket
def get_basket_quantity():
    total, basket_items = get_basket_data()
    total_quantity = 0

    for item in basket_items:
        total_quantity += item['quantity']

    return total_quantity


# returns the data about the customer currently logged in
def get_customer():
    connection, cursor = get_db_connection()

    cursor.execute("SELECT * FROM customers WHERE customer_id = ?", (session['customer_id'],))
    customer = cursor.fetchone()
    connection.close()

    return customer


# returns the data about the producer currently logged in
def get_producer():
    connection, cursor = get_db_connection()

    cursor.execute("SELECT * FROM producers WHERE producer_id = ?", (session['producer_id'],))
    producer = cursor.fetchone()
    connection.close()

    return producer


# returns all the orders (that aren't complete) that have products owned by the producer currently logged in
def get_producer_orders():
    connection, cursor = get_db_connection()
    producer = get_producer()

    query = """
            SELECT o.order_id, \
                   p.product_id, \
                   o.order_date, \
                   p.name, \
                   op.quantity, \
                   o.method, \
                   o.del_col_date, \
                   o.status
            FROM products p
                     JOIN order_products op ON p.product_id = op.product_id
                     JOIN orders o ON op.order_id = o.order_id
            WHERE p.producer_id = ? \
              AND o.status != ? \
            """

    cursor.execute(query, (producer[0], "Collected/Delivered",))
    results = cursor.fetchall()
    connection.close()

    # Convert to list of dictionaries (clean structure)
    orders_list = []
    for row in results:
        orders_list.append({
            "order_id": row[0],
            "product_id": row[1],
            "order_date": row[2],
            "product_name": row[3],
            "quantity": row[4],
            "method": row[5],
            "col_del_date": row[6],
            "status": row[7]
        })

    return orders_list


# returns all the products that the logged in producer is selling
def get_producer_products():
    connection, cursor = get_db_connection()
    producer = get_producer()

    cursor.execute("SELECT * FROM products WHERE producer_id = ?", (producer[0],))
    products = cursor.fetchall()
    connection.close()

    return products


# returns all the orders that the customer that is currently logged in has ordered
def get_customer_orders():
    connection, cursor = get_db_connection()
    customer = get_customer()

    query = """
            SELECT o.order_id, \
                   p.product_id, \
                   o.order_date, \
                   p.name, \
                   op.quantity, \
                   o.method, \
                   o.del_col_date, \
                   o.status
            FROM products p
                     JOIN order_products op ON p.product_id = op.product_id
                     JOIN orders o ON op.order_id = o.order_id
                     JOIN customers c ON c.customer_id = o.customer_id
            WHERE c.customer_id = ? \
              AND o.status != ? \
            """

    cursor.execute(query, (customer[0], "Collected/Delivered",))
    current_results = cursor.fetchall()

    query = """
            SELECT o.order_id, \
                   p.product_id, \
                   o.order_date, \
                   p.name, \
                   op.quantity, \
                   o.method, \
                   o.del_col_date, \
                   o.status
            FROM products p
                     JOIN order_products op ON p.product_id = op.product_id
                     JOIN orders o ON op.order_id = o.order_id
                     JOIN customers c ON c.customer_id = o.customer_id
            WHERE c.customer_id = ? \
              AND o.status = ? \
            """

    cursor.execute(query, (customer[0], "Collected/Delivered",))
    past_results = cursor.fetchall()

    connection.close()

    # Convert to list of dictionaries
    current_orders_list = []
    past_orders_list = []

    for row in current_results:
        current_orders_list.append({
            "order_id": row[0],
            "product_id": row[1],
            "order_date": row[2],
            "product_name": row[3],
            "quantity": row[4],
            "method": row[5],
            "col_del_date": row[6],
            "status": row[7]
        })

    for row in past_results:
        past_orders_list.append({
            "order_id": row[0],
            "product_id": row[1],
            "order_date": row[2],
            "product_name": row[3],
            "quantity": row[4],
            "method": row[5],
            "col_del_date": row[6],
            "status": row[7]
        })

    return current_orders_list, past_orders_list


# landing page
@app.route("/")
def index():
    # include on almost every route, used in navbar.html to display certain button depending on user type
    # and basket quantity
    log_in = get_log_in_status()
    total_quantity = get_basket_quantity()

    # gathers all the products and creates a list of the first 4 for the homepage
    connection, cursor = get_db_connection()
    cursor.execute("SELECT * FROM products")
    all_products = cursor.fetchall()
    connection.close()
    product_list = [all_products[0], all_products[1], all_products[2], all_products[3]]

    return render_template("index.html", log_in=log_in, products=product_list,
                           total_quantity=total_quantity)


# route that takes the input from the search bar and returns the relevant products
@app.route("/product-search", methods=["POST"])
def product_search():
    log_in = get_log_in_status()
    total_quantity = get_basket_quantity()
    search = request.form.get("product-search")
    connection, cursor = get_db_connection()

    cursor.execute("SELECT * FROM products WHERE name LIKE ?", (search,))
    all_products = cursor.fetchall()
    connection.close()

    return render_template("products.html", products=all_products, log_in=log_in, search=True,
                           user_search=search, total_quantity=total_quantity)


# about page - gathers data on all producers to show on the page
@app.route("/about")
def about():
    log_in = get_log_in_status()
    total_quantity = get_basket_quantity()

    connection, cursor = get_db_connection()

    cursor.execute("SELECT * FROM producers")
    all_producers = cursor.fetchall()
    connection.close()
    return render_template("about.html", log_in=log_in, producers=all_producers,
                           total_quantity=total_quantity)


# products page - gathers data on all products to display them
@app.route("/products")
def products():
    log_in = get_log_in_status()
    total_quantity = get_basket_quantity()
    connection, cursor = get_db_connection()

    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS products
                   (
                       product_id
                       INTEGER
                       NOT
                       NULL
                       PRIMARY
                       KEY,
                       producer_id
                       INTEGER
                       NOT
                       NULL,
                       name
                       TEXT
                       NOT
                       NULL,
                       description
                       TEXT
                       NOT
                       NULL,
                       price
                       FLOAT
                       NOT
                       NULL,
                       stock_count
                       INTEGER
                       NOT
                       NULL
                   )
                   """)

    cursor.execute("SELECT * FROM products")
    all_products = cursor.fetchall()
    connection.close()

    return render_template("products.html", log_in=log_in, products=all_products, search=False,
                           total_quantity=total_quantity)


# individual products page - gather information on the specific products to display it
@app.route("/product/<product_id>")
def product(product_id):
    log_in = get_log_in_status()
    total_quantity = get_basket_quantity()
    connection, cursor = get_db_connection()

    cursor.execute("SELECT * FROM products WHERE product_id = ?", (product_id,))
    chosen_product = cursor.fetchone()

    cursor.execute("SELECT * FROM producers WHERE producer_id = ?", (chosen_product[1],))
    chosen_producer = cursor.fetchone()
    connection.close()

    return render_template("individual_product.html", product=chosen_product,
                           producer=chosen_producer, log_in=log_in, total_quantity=total_quantity)


# basket page - gather data on the current items in the basket
@app.route("/basket")
def basket():
    log_in = get_log_in_status()
    total_quantity = get_basket_quantity()
    total, basket_items = get_basket_data()

    message = request.args.get("message")

    return render_template("basket.html", log_in=log_in, basket=basket_items, total=total,
                           message=message, total_quantity=total_quantity)


# adds the item to the basket if there is enough in stock
@app.route("/add-to-basket/<product_id>")
def add_to_basket(product_id):
    connection, cursor = get_db_connection()
    cursor.execute("SELECT * FROM products WHERE product_id = ?", (product_id,))
    product = cursor.fetchone()
    connection.close()

    total, basket_data = get_basket_data()

    for item in basket_data:
        total_quantity = item['quantity'] + 1
        if item["id"] == int(product_id) and total_quantity > product[5]:
            return redirect("/basket?message=Product%20quantity%20reached")
    shopping_basket.add(product_id, quantity=1)
    return redirect("/basket")


# removes the item from the basket
@app.route("/subtract-from-basket/<product_id>")
def subtract_from_basket(product_id):
    shopping_basket.subtract(product_id, quantity=1)
    return redirect("/basket")


# gather data on the items in the basket to display on the page
@app.route("/checkout")
def checkout():
    log_in = get_log_in_status()
    total_quantity = get_basket_quantity()
    if log_in == "customer":
        total, basket_items = get_basket_data()
        customer = get_customer()
        return render_template("checkout.html", log_in=log_in, basket=basket_items, total=total,
                               customer=customer, total_quantity=total_quantity)
    return redirect("/log-in")


# gather information from user inputs to complete checkout
@app.route("/checkout", methods=["POST"])
def checkout_post():
    log_in = get_log_in_status()
    if log_in == "customer":
        method = request.form.get("method")
        date = request.form.get("date")
        payment = request.form.get("payment")
        customer = get_customer()
        order_items = []

        total, basket_data = get_basket_data()
        loyalty_points = math.floor(float(total))
        for item in basket_data:
            order_items.append([item['id'], item['quantity']])

        connection, cursor = get_db_connection()

        # updates loyalty points
        cursor.execute("UPDATE customers SET loyalty_points = ? WHERE customer_id = ?",
                       (customer[4] + loyalty_points, customer[0]))
        connection.commit()

        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS orders
                       (
                           order_id
                           INTEGER
                           NOT
                           NULL
                           PRIMARY
                           KEY,
                           customer_id
                           INTEGER
                           NOT
                           NULL,
                           order_date
                           TIMESTAMP
                           NOT
                           NULL
                           DEFAULT
                           CURRENT_TIMESTAMP,
                           total_cost
                           FLOAT
                           NOT
                           NULL,
                           payment_method
                           TEXT
                           NOT
                           NULL,
                           method
                           TEXT
                           NOT
                           NULL,
                           del_col_date
                           DATETIME
                           NOT
                           NULL,
                           status
                           TEXT
                           NOT
                           NULL
                       )
                       ''')

        cursor.execute('''
                       CREATE TABLE IF NOT EXISTS order_products
                       (
                           order_products_id
                           INTEGER
                           NOT
                           NULL
                           PRIMARY
                           KEY,
                           order_id
                           INTEGER
                           NOT
                           NULL,
                           product_id
                           INTEGER
                           NOT
                           NULL,
                           quantity
                           INTEGER
                           NOT
                           NULL
                       )
                       ''')

        # creates order in orders table
        cursor.execute('''
                       INSERT INTO orders (customer_id,
                                           total_cost,
                                           payment_method,
                                           method,
                                           del_col_date,
                                           status)
                       VALUES (?, ?, ?, ?, ?, ?)''',
                       (customer[0], total, payment, method, date, "Ordered"))

        cursor.execute("SELECT * FROM orders ORDER BY order_id DESC LIMIT 1")
        order = cursor.fetchone()

        connection.commit()

        # adds each item ordered to order_products table and assigns it the the correct order_id
        for item in order_items:
            cursor.execute("SELECT * FROM products WHERE product_id = ?", (item[0],))
            product = cursor.fetchone()
            cursor.execute('''
                           INSERT INTO order_products (order_id,
                                                       product_id,
                                                       quantity)
                           VALUES (?, ?, ?)''',
                           (order[0], item[0], item[1]))

            # changes stock count due to ordered items
            new_quantity = product[5] - item[1]
            cursor.execute("UPDATE products SET stock_count = ? WHERE product_id = ?",
                           (new_quantity, item[0]))
            connection.commit()

        connection.close()
        shopping_basket.clear()  # empties shopping basket
        return redirect("/customer-dashboard?message=Order%20placed%20successfully")
    return redirect("/log-in")


# login page
@app.route("/log-in")
def login():
    message = request.args.get("message")
    log_in = get_log_in_status()
    total_quantity = get_basket_quantity()
    if log_in == "customer":
        return redirect("/customer-dashboard")
    elif log_in == "producer":
        return redirect("/producer-dashboard")
    else:
        return render_template("login.html", log_in=log_in, total_quantity=total_quantity,
                               message=message)


# gathers information to log the user in
@app.route("/log-in", methods=["POST"])
def login_post():
    email = request.form.get("email")
    password = request.form.get("password")
    form_type = request.form.get("form_type")

    check_email = check_for_sqli(email)
    check_password = check_for_sqli(password)

    if check_email is False and check_password is False:

        connection, cursor = get_db_connection()

        if form_type == "customer":
            # searches for email address
            cursor.execute("SELECT * FROM customers WHERE email = ?", (email,))
            user = cursor.fetchone()
            connection.close()
            try:
                # checks if entered password is the hashed one in db
                if user and ph.verify(user[3], password.strip()):

                    session["customer_id"] = user[0]  # creates session in cookies
                    return redirect("/customer-dashboard")
                else:
                    return redirect("/log-in?message=Invalid%20Credentials")
                # error handling
            except (VerifyMismatchError, InvalidHashError):
                return redirect("/log-in?message=Invalid%20Credentials")
        elif form_type == "producer":
            # searches for email address
            cursor.execute("SELECT * FROM producers WHERE email = ?", (email,))
            user = cursor.fetchone()
            connection.close()
            try:
                # checks if entered password is the hashed one in db
                if user and ph.verify(user[3], password.strip()):
                    session["producer_id"] = user[0]  # creates session in cookies
                    return redirect("/producer-dashboard")
                else:
                    return redirect("/log-in?message=Invalid%20Credentials")
                # error handling
            except (VerifyMismatchError, InvalidHashError):
                return redirect("/log-in?message=Invalid%20Credentials")

        return redirect("/log-in?message=Invalid%20Credentials")

    return redirect("/log-in?message=Invalid%20Credentials")


# sign up page
@app.route("/sign-up")
def signup():
    message = request.args.get("message")
    log_in = get_log_in_status()
    total_quantity = get_basket_quantity()
    if log_in == "customer":
        return redirect("/customer-dashboard")
    elif log_in == "producer":
        return redirect("/producer-dashboard")
    else:
        return render_template("signup.html", message=message, log_in=log_in,
                               total_quantity=total_quantity)


# gathers information to sign the user up
@app.route("/sign-up", methods=["POST"])
def signup_post():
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
                               customer_id
                               INTEGER
                               NOT
                               NULL
                               PRIMARY
                               KEY
                               AUTOINCREMENT,
                               name
                               TEXT
                               NOT
                               NULL,
                               email
                               TEXT
                               NOT
                               NULL,
                               password
                               TEXT
                               NOT
                               NULL,
                               loyalty_points
                               INTEGER
                               NOT
                               NULL,
                               created_at
                               TIMESTAMP
                               NOT
                               NULL
                               DEFAULT
                               CURRENT_TIMESTAMP
                           )
                           """)
            # checks if email already in system
            cursor.execute("SELECT * FROM customers WHERE email = ?", (email,))
            existing_user = cursor.fetchall()
            if len(existing_user) > 0:
                return redirect("/sign-up?message=Email%20already%20registered")

            else:
                # hashes password and adds it to the database
                hashed_password = ph.hash(password)
                loyalty_points = 0
                cursor.execute("""
                               INSERT INTO customers (name, email, password, loyalty_points)
                               VALUES (?, ?, ?, ?)""", (name, email, hashed_password, loyalty_points))

                cursor.execute("SELECT * FROM customers WHERE email = ?", (email,))
                customer_id = cursor.fetchall()[0][0]

                connection.commit()
                connection.close()

                session["customer_id"] = customer_id  # creates session
                return redirect("/customer-dashboard")
        elif form_type == "producer":
            about = request.form.get("about")
            about_check = check_for_sqli(about)
            if about_check is False:
                cursor.execute("""
                               CREATE TABLE IF NOT EXISTS producers
                               (
                                   producer_id
                                   INTEGER
                                   NOT
                                   NULL
                                   PRIMARY
                                   KEY
                                   AUTOINCREMENT,
                                   name
                                   TEXT
                                   NOT
                                   NULL,
                                   email
                                   TEXT
                                   NOT
                                   NULL,
                                   password
                                   TEXT
                                   NOT
                                   NULL,
                                   about
                                   TEXT
                                   NOT
                                   NULL,
                                   created_at
                                   TIMESTAMP
                                   NOT
                                   NULL
                                   DEFAULT
                                   CURRENT_TIMESTAMP
                               )
                               """)

                # checks if email already in system
                cursor.execute("SELECT * FROM producers WHERE email = ?", (email,))
                existing_user = cursor.fetchall()
                if len(existing_user) > 0:
                    return redirect("/sign-up?message=Email%20already%20registered")

                else:
                    # hashes password and adds it to the database
                    hashed_password = ph.hash(password)
                    cursor.execute("""
                                   INSERT INTO producers (name, email, password, about)
                                   VALUES (?, ?, ?, ?)""", (name, email, hashed_password, about))

                    cursor.execute("SELECT * FROM producers WHERE email = ?", (email,))
                    producer_id = cursor.fetchall()[0][0]

                    connection.commit()
                    connection.close()

                    session["producer_id"] = producer_id  # creates session
                    return redirect("/producer-dashboard")
            return redirect("/sign-up?message=Invalid%20Credentials")
        return redirect("/sign-up?message=Invalid%20Credentials")
    return redirect("/sign-up?message=Invalid%20Credentials")


# log out page - session will be popped
@app.route("/logout")
def logout():
    if "customer_id" in session:
        session.pop("customer_id")
    elif "producer_id" in session:
        session.pop("producer_id")
    return redirect("/")


# customer dashboard - only accessible when customer logged in - gathers data on customer
@app.route("/customer-dashboard")
def customer_dashboard():
    if "customer_id" in session:
        message = request.args.get("message")
        customer = get_customer()
        current_orders, past_orders = get_customer_orders()
        total_quantity = get_basket_quantity()
        return render_template("customer_dashboard.html", log_in="customer",
                               total_quantity=total_quantity, message=message, customer=customer,
                               current_orders=current_orders, past_orders=past_orders)
    elif "producer_id" in session:
        return redirect("/producer-dashboard")
    else:
        return redirect("/log-in")


# updates the customer details depending on data inputted
@app.route("/edit-customer-details", methods=["POST"])
def edit_customer_details():
    if "customer_id" in session:
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")

        customer = get_customer()
        connection, cursor = get_db_connection()
        if name != "":
            connection, cursor = get_db_connection()
            cursor.execute("UPDATE customers SET name = ? WHERE customer_id = ?",
                           (name, customer[0]))

        if email != "":
            connection, cursor = get_db_connection()
            cursor.execute("UPDATE customers SET email = ? WHERE customer_id = ?",
                           (email, customer[0]))

        if password != "":
            connection, cursor = get_db_connection()
            hashed_password = ph.hash(password)
            cursor.execute("UPDATE customers SET password = ? WHERE customer_id = ?",
                           (hashed_password, customer[0]))

        connection.commit()
        connection.close()

        return redirect("/customer-dashboard?message=Details%20updated")


# producer dashboard - only accessible when producer logged in - gathers data on producer
@app.route("/producer-dashboard")
def producer_dashboard():
    total_quantity = get_basket_quantity()
    if "customer_id" in session:
        return redirect("/customer-dashboard")
    elif "producer_id" in session:
        order_list = get_producer_orders()
        producer = get_producer()
        products = get_producer_products()
        message = request.args.get("message")
        return render_template("producer_dashboard.html", log_in="producer",
                               total_quantity=total_quantity, producer=producer, message=message, order_list=order_list,
                               products=products)
    else:
        return redirect("/log-in")


# updates the producer details depending on data inputted
@app.route("/edit-producer-details", methods=["POST"])
def edit_producer_details():
    if "producer_id" in session:
        connection, cursor = get_db_connection()
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        about = request.form.get("about")

        producer = get_producer()

        if name != "":
            connection, cursor = get_db_connection()
            cursor.execute("UPDATE producers SET name = ? WHERE producer_id = ?",
                           (name, producer[0]))

        if email != "":
            connection, cursor = get_db_connection()
            cursor.execute("UPDATE producers SET email = ? WHERE producer_id = ?",
                           (email, producer[0]))

        if password != "":
            connection, cursor = get_db_connection()
            hashed_password = ph.hash(password)
            cursor.execute("UPDATE producers SET password = ? WHERE producer_id = ?",
                           (hashed_password, producer[0]))

        if about != "":
            connection, cursor = get_db_connection()
            cursor.execute("UPDATE producers SET about = ? WHERE producer_id = ?",
                           (about, producer[0]))
        connection.commit()
        connection.close()

        return redirect("/producer-dashboard?message=Details%20updated")


# updates the order status
@app.route('/update-order-status/<int:order_id>', methods=['POST'])
def update_order_status(order_id):
    status = request.form.get('status')
    connection, cursor = get_db_connection()
    cursor.execute("UPDATE orders SET status = ? WHERE order_id = ?",
                   (status, order_id))
    connection.commit()
    connection.close()
    return redirect("/producer-dashboard")


# adds a new product by adding the details to the db and saving the image to the product image directory
@app.route("/add-product", methods=["POST"])
def add_product():
    if "producer_id" in session:
        image = request.files['image']
        name = request.form.get("name")
        price = request.form.get("price")
        stock = request.form.get("stock")
        description = request.form.get("description")

        producer = get_producer()

        if float(price) < 0:
            return redirect("/producer-dashboard?message=Product%20price%20must%20be%20positive")
        elif float(stock) < 0:
            return redirect("/producer-dashboard?message=Product%20stock%20must%20be%20positive")
        else:
            connection, cursor = get_db_connection()
            cursor.execute('''
                           INSERT INTO products (producer_id,
                                                 name,
                                                 description,
                                                 price,
                                                 stock_count)
                           VALUES (?, ?, ?, ?, ?)''',
                           (producer[0], name, description, price, stock))
            connection.commit()

            product_id = cursor.lastrowid

            connection.close()

            product_image_folder = os.path.join('static', 'images', 'products')
            product_image_name = str(product_id) + ".jpg"

            filepath = os.path.join(product_image_folder, product_image_name)
            image.save(filepath)

            return redirect("/producer-dashboard?message=Product%20added")
    else:
        return redirect("/log-in")


# gathers data on chosen product to display
@app.route("/update-product/<int:product_id>")
def update_product(product_id):
    log_in = get_log_in_status()
    if log_in == "producer":
        total_quantity = get_basket_quantity()

        connection, cursor = get_db_connection()
        cursor.execute("SELECT * FROM products WHERE product_id = ?",
                       (product_id,))
        product = cursor.fetchone()
        connection.close()

        return render_template("update_product.html", product=product,
                               log_in=log_in, total_quantity=total_quantity)
    else:
        return redirect("/log-in")


# updates the product details depending on data inputted
@app.route("/update-product/<int:product_id>", methods=["POST"])
def update_product_post(product_id):
    product_name = request.form.get('product-name')
    product_price = request.form.get('product-price')
    product_stock = request.form.get('product-stock')
    product_description = request.form.get('product-description')

    connection, cursor = get_db_connection()

    if product_name != "":
        cursor.execute("UPDATE products SET name = ? WHERE product_id = ?",
                       (product_name, product_id))

    if product_price != "":
        if float(product_price) >= 0:
            cursor.execute("UPDATE products SET price = ? WHERE product_id = ?",
                           (product_price, product_id))
        else:
            connection.commit()
            connection.close()
            return redirect("/producer-dashboard?message=Product%20price%20must%20be%20positive")

    if product_stock != "":
        if int(product_stock) >= 0:
            cursor.execute("UPDATE products SET stock_count = ? WHERE product_id = ?",
                           (product_stock, product_id))
        else:
            connection.commit()
            connection.close()
            return redirect("/producer-dashboard?message=Product%20stock%20must%20be%20positive")

    if product_description != "":
        cursor.execute("UPDATE products SET description = ? WHERE product_id = ?",
                       (product_description, product_id))

    connection.commit()
    connection.close()

    return redirect("/producer-dashboard?message=Product%20updated")


# removes the chosen product from the database
@app.route("/delete-product/<int:product_id>")
def delete_product(product_id):
    log_in = get_log_in_status()
    if log_in == "producer":
        connection, cursor = get_db_connection()
        cursor.execute("DELETE FROM products WHERE product_id = ?",
                       (product_id,))
        connection.commit()
        connection.close()
        return redirect("/producer-dashboard?message=Product%20deleted")


# legal and privacy policy page
@app.route("/legal")
@app.route("/privacy-policy")
def legal_privacy():
    log_in = get_log_in_status()
    total_quantity = get_basket_quantity()
    return render_template("legal_privacy.html", log_in=log_in, total_quantity=total_quantity)


# handles any website errors and brings up customer page
@app.errorhandler(404)
def page_not_found(e):
    log_in = get_log_in_status()
    total_quantity = get_basket_quantity()
    return render_template("error.html", log_in=log_in, total_quantity=total_quantity, error=e)


# runs the app
if __name__ == "__main__":
    app.run(debug=True)