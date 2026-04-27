import sqlite3

def initialize_db():
    connection = sqlite3.connect("database.db")
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
        product_id INTEGER NOT NULL PRIMARY KEY,
        producer_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        description TEXT NOT NULL,
        price FLOAT NOT NULL,
        stock_count INTEGER NOT NULL)
        """)

    cursor.execute('''
                CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER NOT NULL PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                order_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                total_cost FLOAT NOT NULL,
                payment_method TEXT NOT NULL,
                method TEXT NOT NULL,
                del_col_date DATETIME NOT NULL,
                status TEXT NOT NULL )
            ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS order_products (
        order_products_id INTEGER NOT NULL PRIMARY KEY,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL)
    ''')

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
        customer_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        password TEXT NOT NULL,
        loyalty_points INTEGER NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS producers (
        producer_id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        password TEXT NOT NULL,
        about TEXT NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)
    """)

    connection.commit()

    connection.close()