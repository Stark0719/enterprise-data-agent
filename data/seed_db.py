"""
Database seeding script for the Enterprise Data Insights Agent.

Creates a realistic e-commerce SQLite database with customers, products,
orders, and order items spanning 12 months of data with seasonal trends.
"""

import sqlite3
import random
import os
from datetime import datetime, timedelta
from pathlib import Path

# Seed for reproducibility
random.seed(42)

DB_PATH = Path(__file__).parent / "enterprise.db"

# --- Realistic Data Templates ---

FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael",
    "Linda", "David", "Elizabeth", "William", "Barbara", "Richard", "Susan",
    "Joseph", "Jessica", "Thomas", "Sarah", "Christopher", "Karen", "Charles",
    "Lisa", "Daniel", "Nancy", "Matthew", "Betty", "Anthony", "Margaret",
    "Mark", "Sandra", "Donald", "Ashley", "Steven", "Dorothy", "Paul",
    "Kimberly", "Andrew", "Emily", "Joshua", "Donna", "Kenneth", "Michelle",
    "Kevin", "Carol", "Brian", "Amanda", "George", "Melissa", "Timothy", "Deborah",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez",
    "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
    "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark",
    "Ramirez", "Lewis", "Robinson", "Walker", "Young", "Allen", "King",
    "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores", "Green",
    "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
    "Carter", "Roberts",
]

SEGMENTS = ["Enterprise", "Mid-Market", "Small Business", "Startup"]
REGIONS = ["North America", "Europe", "Asia Pacific", "Latin America"]

PRODUCTS = [
    # (name, category, price, cost)
    ("Cloud Platform License", "Software", 2499.99, 500.00),
    ("Data Analytics Suite", "Software", 1899.99, 380.00),
    ("CRM Professional", "Software", 799.99, 160.00),
    ("Security Gateway", "Software", 1299.99, 260.00),
    ("API Management Tool", "Software", 599.99, 120.00),
    ("DevOps Pipeline Pro", "Software", 999.99, 200.00),
    ("ML Model Server", "Software", 3499.99, 700.00),
    ("Database Cluster License", "Software", 1599.99, 320.00),
    ("Enterprise Firewall", "Hardware", 4999.99, 2500.00),
    ("Network Switch 48-Port", "Hardware", 1299.99, 650.00),
    ("Rack Server Unit", "Hardware", 7999.99, 4000.00),
    ("SSD Storage Array", "Hardware", 5499.99, 2750.00),
    ("Load Balancer Appliance", "Hardware", 3299.99, 1650.00),
    ("Wireless Access Point", "Hardware", 399.99, 200.00),
    ("UPS Battery Backup", "Hardware", 899.99, 450.00),
    ("Implementation Package", "Services", 14999.99, 7500.00),
    ("Training Workshop (5-day)", "Services", 4999.99, 2000.00),
    ("Architecture Review", "Services", 7999.99, 3200.00),
    ("24/7 Premium Support", "Services", 2999.99, 900.00),
    ("Data Migration Service", "Services", 9999.99, 4000.00),
    ("Compliance Audit", "Services", 5999.99, 2400.00),
    ("Managed Cloud Hosting", "Services", 1999.99, 800.00),
    ("Basic Support Plan", "Support", 499.99, 100.00),
    ("Standard Support Plan", "Support", 999.99, 200.00),
    ("Premium Support Plan", "Support", 1999.99, 400.00),
    ("Platinum Support Plan", "Support", 3999.99, 800.00),
    ("Monitoring Dashboard", "Software", 699.99, 140.00),
    ("Log Management System", "Software", 899.99, 180.00),
    ("Container Orchestrator", "Software", 1199.99, 240.00),
    ("Identity Management Suite", "Software", 1499.99, 300.00),
]

ORDER_STATUSES = ["completed", "completed", "completed", "completed",
                  "processing", "shipped", "cancelled"]

# Seasonal multipliers by month (1=Jan, 12=Dec)
SEASONAL_MULTIPLIER = {
    1: 0.7,   # Post-holiday slump
    2: 0.75,
    3: 0.9,
    4: 1.0,
    5: 1.0,
    6: 1.1,   # Mid-year budget spend
    7: 0.85,
    8: 0.8,
    9: 1.1,   # Q3 push
    10: 1.2,
    11: 1.3,  # Q4 budget flush
    12: 1.4,  # Year-end spending
}


def create_tables(conn: sqlite3.Connection) -> None:
    """Create all database tables and views."""
    cursor = conn.cursor()

    cursor.executescript("""
        DROP TABLE IF EXISTS order_items;
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS customers;
        DROP VIEW IF EXISTS revenue_summary;

        CREATE TABLE customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            segment TEXT NOT NULL,
            region TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            cost REAL NOT NULL
        );

        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            order_date TEXT NOT NULL,
            status TEXT NOT NULL,
            total_amount REAL NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        );

        CREATE TABLE order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        );

        CREATE VIEW revenue_summary AS
        SELECT
            o.id AS order_id,
            o.order_date,
            o.status,
            c.name AS customer_name,
            c.segment AS customer_segment,
            c.region AS customer_region,
            p.name AS product_name,
            p.category AS product_category,
            oi.quantity,
            oi.unit_price,
            (oi.quantity * oi.unit_price) AS line_total,
            p.cost AS unit_cost,
            (oi.quantity * (oi.unit_price - p.cost)) AS line_profit
        FROM order_items oi
        JOIN orders o ON oi.order_id = o.id
        JOIN customers c ON o.customer_id = c.id
        JOIN products p ON oi.product_id = p.id;
    """)

    conn.commit()


def seed_customers(conn: sqlite3.Connection) -> list[int]:
    """Insert 50 customers and return their IDs."""
    cursor = conn.cursor()
    customer_ids = []

    used_emails: set[str] = set()
    for i in range(50):
        first = FIRST_NAMES[i]
        last = LAST_NAMES[i]
        name = f"{first} {last}"

        email_base = f"{first.lower()}.{last.lower()}"
        email = f"{email_base}@example.com"
        if email in used_emails:
            email = f"{email_base}{i}@example.com"
        used_emails.add(email)

        segment = random.choice(SEGMENTS)
        region = random.choice(REGIONS)

        # Customers created over the past 2 years
        days_ago = random.randint(60, 730)
        created_at = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")

        cursor.execute(
            "INSERT INTO customers (name, email, segment, region, created_at) VALUES (?, ?, ?, ?, ?)",
            (name, email, segment, region, created_at),
        )
        customer_ids.append(cursor.lastrowid)

    conn.commit()
    return customer_ids


def seed_products(conn: sqlite3.Connection) -> list[int]:
    """Insert 30 products and return their IDs."""
    cursor = conn.cursor()
    product_ids = []

    for name, category, price, cost in PRODUCTS:
        cursor.execute(
            "INSERT INTO products (name, category, price, cost) VALUES (?, ?, ?, ?)",
            (name, category, price, cost),
        )
        product_ids.append(cursor.lastrowid)

    conn.commit()
    return product_ids


def seed_orders(
    conn: sqlite3.Connection,
    customer_ids: list[int],
    product_ids: list[int],
) -> None:
    """Generate 500+ orders with seasonal distribution across 12 months."""
    cursor = conn.cursor()

    # Start date: 12 months ago
    start_date = datetime.now() - timedelta(days=365)
    total_orders = 0

    for month_offset in range(12):
        month_start = start_date + timedelta(days=month_offset * 30)
        month_num = month_start.month
        multiplier = SEASONAL_MULTIPLIER[month_num]

        # Base ~42 orders/month, adjusted by seasonal multiplier
        num_orders = int(42 * multiplier) + random.randint(-3, 3)

        for _ in range(num_orders):
            customer_id = random.choice(customer_ids)
            order_day = random.randint(0, 29)
            order_date = (month_start + timedelta(days=order_day)).strftime("%Y-%m-%d")
            status = random.choice(ORDER_STATUSES)

            # Each order has 1-5 line items
            num_items = random.choices([1, 2, 3, 4, 5], weights=[30, 35, 20, 10, 5])[0]
            selected_products = random.sample(product_ids, min(num_items, len(product_ids)))

            cursor.execute(
                "INSERT INTO orders (customer_id, order_date, status, total_amount) VALUES (?, ?, ?, ?)",
                (customer_id, order_date, status, 0),
            )
            order_id = cursor.lastrowid

            total_amount = 0.0
            for prod_id in selected_products:
                cursor.execute("SELECT price FROM products WHERE id = ?", (prod_id,))
                base_price = cursor.fetchone()[0]

                quantity = random.choices([1, 2, 3, 5, 10], weights=[50, 25, 15, 7, 3])[0]
                # Slight price variation (volume discounts, etc.)
                unit_price = round(base_price * random.uniform(0.9, 1.0), 2)
                line_total = round(quantity * unit_price, 2)
                total_amount += line_total

                cursor.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                    (order_id, prod_id, quantity, unit_price),
                )

            cursor.execute(
                "UPDATE orders SET total_amount = ? WHERE id = ?",
                (round(total_amount, 2), order_id),
            )
            total_orders += 1

    conn.commit()
    print(f"Seeded {total_orders} orders.")


def main() -> None:
    """Seed the database with sample data."""
    # Remove existing DB
    if DB_PATH.exists():
        DB_PATH.unlink()

    print(f"Creating database at {DB_PATH}")
    conn = sqlite3.connect(str(DB_PATH))

    try:
        create_tables(conn)
        print("Tables created.")

        customer_ids = seed_customers(conn)
        print(f"Seeded {len(customer_ids)} customers.")

        product_ids = seed_products(conn)
        print(f"Seeded {len(product_ids)} products.")

        seed_orders(conn, customer_ids, product_ids)

        # Print summary stats
        cursor = conn.cursor()
        for table in ["customers", "products", "orders", "order_items"]:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")  # noqa: S608
            count = cursor.fetchone()[0]
            print(f"  {table}: {count} rows")

        cursor.execute("SELECT MIN(order_date), MAX(order_date) FROM orders")
        min_date, max_date = cursor.fetchone()
        print(f"  Order date range: {min_date} to {max_date}")

        cursor.execute("SELECT SUM(total_amount) FROM orders WHERE status = 'completed'")
        total_rev = cursor.fetchone()[0]
        print(f"  Total completed revenue: ${total_rev:,.2f}")

        print("\nDatabase seeded successfully!")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
