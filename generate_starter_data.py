import sqlite3
import random
from datetime import datetime, timedelta
from pathlib import Path

# تثبيت البذرة العشوائية لضمان تطابق الأرقام تماماً أثناء تسجيل الكورس
random.seed(42)

DB_PATH = Path("data/nilecart_analytics.db")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def create_schema(cursor):
    cursor.executescript("""
    DROP TABLE IF EXISTS orders;
    DROP TABLE IF EXISTS marketing_spend;
    DROP TABLE IF EXISTS products;

    CREATE TABLE products (
        product_id INTEGER PRIMARY KEY,
        product_name TEXT NOT NULL,
        category TEXT NOT NULL,
        unit_price REAL NOT NULL,
        unit_cost REAL NOT NULL
    );

    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_date TEXT NOT NULL,
        customer_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        region TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        total_revenue REAL NOT NULL,
        total_cost REAL NOT NULL,
        status TEXT NOT NULL,
        return_reason TEXT,
        FOREIGN KEY (product_id) REFERENCES products(product_id)
    );

    CREATE TABLE marketing_spend (
        spend_id INTEGER PRIMARY KEY AUTOINCREMENT,
        spend_date TEXT NOT NULL,
        category TEXT NOT NULL,
        channel TEXT NOT NULL,
        spend_amount REAL NOT NULL,
        clicks INTEGER NOT NULL,
        conversions INTEGER NOT NULL
    );
    """)

def populate_products(cursor):
    products = [
        (1, "Wireless Noise-Canceling Headphones", "Electronics", 2500.0, 1600.0),
        (2, "Smart Fitness Watch Pro", "Electronics", 3200.0, 2100.0),
        (3, "Portable Power Bank 20000mAh", "Electronics", 1100.0, 650.0),
        (4, "Cotton Casual Jacket", "Fashion", 1400.0, 700.0),
        (5, "Running Sneakers X1", "Fashion", 1800.0, 950.0),
        (6, "Classic Denim Jeans", "Fashion", 950.0, 450.0),
        (7, "Espresso Coffee Maker", "Home & Kitchen", 4200.0, 2700.0),
        (8, "Air Fryer Digital 5L", "Home & Kitchen", 3600.0, 2300.0),
        (9, "Granite Cookware Set", "Home & Kitchen", 2900.0, 1800.0),
        (10, "Vitamin C Serum", "Beauty", 650.0, 220.0),
        (11, "Hydrating Facial Cleanser", "Beauty", 480.0, 160.0),
    ]
    cursor.executemany(
        "INSERT INTO products VALUES (?, ?, ?, ?, ?)", products
    )
    return products

def generate_data(cursor, products):
    # تاريخ مرجعي ثابت لنهاية الأسبوع الثامن
    end_date = datetime(2026, 11, 18)
    start_date = end_date - timedelta(days=55)  # 56 يوماً = 8 أسابيع كاملة

    regions = ["Cairo", "Alexandria", "Giza", "Delta"]
    region_weights = [0.45, 0.25, 0.20, 0.10]

    channels = ["Meta Ads", "Google Search", "TikTok Ads"]
    categories = ["Electronics", "Fashion", "Home & Kitchen", "Beauty"]

    for day_offset in range(56):
        current_date = start_date + timedelta(days=day_offset)
        date_str = current_date.strftime("%Y-%m-%d")
        is_week_8 = day_offset >= 49  # آخر 7 أيام (الأسبوع الحالي)

        # 1. توليد الطلبات اليومية
        base_daily_orders = random.randint(48, 62)
        for _ in range(base_daily_orders):
            product = random.choice(products)
            prod_id, _, category, price, cost = product
            region = random.choices(regions, weights=region_weights, k=1)[0]
            quantity = random.choices([1, 2, 3], weights=[0.75, 0.20, 0.05], k=1)[0]

            # تطبيق السيناريو 1: انخفاض طلبات الإلكترونيات في القاهرة بالأسبوع الثامن
            if is_week_8 and category == "Electronics" and region == "Cairo":
                if random.random() < 0.32:
                    continue

            # تحديد حالة الطلب والمرتجعات
            status = "Completed"
            return_reason = None

            if is_week_8 and category == "Electronics" and region == "Cairo":
                if random.random() < 0.26:  # قفزة مرتجعات 26%
                    status = "Returned"
                    return_reason = "Defective Item"
            elif category == "Fashion" and random.random() < 0.08:
                status = "Returned"
                return_reason = "Wrong Size"
            elif random.random() < 0.03:
                status = "Returned"
                return_reason = "Late Delivery"

            revenue = round(price * quantity, 2)
            total_cost = round(cost * quantity, 2)
            customer_id = random.randint(1001, 2500)

            cursor.execute("""
                INSERT INTO orders (
                    order_date, customer_id, product_id, region,
                    quantity, total_revenue, total_cost, status, return_reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                date_str, customer_id, prod_id, region,
                quantity, revenue, total_cost, status, return_reason
            ))

        # تطبيق السيناريو 3: طفرة طلبات الأدوات المنزلية في الإسكندرية بالأسبوع الثامن
        if is_week_8:
            home_products = [p for p in products if p[2] == "Home & Kitchen"]
            extra_orders = random.randint(7, 11)
            for _ in range(extra_orders):
                prod_id, _, _, price, cost = random.choice(home_products)
                quantity = random.choices([1, 2], weights=[0.65, 0.35], k=1)[0]
                cursor.execute("""
                    INSERT INTO orders (
                        order_date, customer_id, product_id, region,
                        quantity, total_revenue, total_cost, status, return_reason
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    date_str, random.randint(1001, 2500), prod_id, "Alexandria",
                    quantity, round(price * quantity, 2), round(cost * quantity, 2),
                    "Completed", None
                ))

        # 2. توليد بيانات الإنفاق الإعلاني اليومي
        for cat in categories:
            for ch in channels:
                spend = round(random.uniform(600, 1100), 2)
                clicks = int(spend * random.uniform(0.8, 1.4))
                conversions = int(clicks * random.uniform(0.03, 0.05))

                # تطبيق السيناريو 2: حرق ميزانية إعلانات الأزياء على تيك توك في الأسبوع الثامن
                if is_week_8 and cat == "Fashion" and ch == "TikTok Ads":
                    spend = round(spend * 2.4, 2)
                    conversions = max(1, int(conversions * 0.7))

                cursor.execute("""
                    INSERT INTO marketing_spend (
                        spend_date, category, channel, spend_amount, clicks, conversions
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (date_str, cat, ch, spend, clicks, conversions))

def main():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    create_schema(cursor)
    products = populate_products(cursor)
    generate_data(cursor, products)
    conn.commit()

    # طباعة ملخص سريع للتأكد من نجاح التوليد
    orders_count = cursor.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    spend_count = cursor.execute("SELECT COUNT(*) FROM marketing_spend").fetchone()[0]
    print(f"Database created successfully at: {DB_PATH}")
    print(f"Total Orders: {orders_count} | Total Marketing Records: {spend_count}")
    conn.close()

if __name__ == "__main__":
    main()