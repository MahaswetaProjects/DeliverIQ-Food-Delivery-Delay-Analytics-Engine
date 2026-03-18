"""
database.py — MySQL layer for DeliverIQ
Loads food_delivery_orders.csv into a MySQL database,
creates indexes, and exposes analytical SQL query functions.

Requirements:
    pip install mysql-connector-python sqlalchemy pymysql

Setup — create a .env file in your project root:
    DB_HOST=localhost
    DB_PORT=3306
    DB_USER=root
    DB_PASSWORD=your_password
    DB_NAME=deliveriq

Or export them as environment variables before running.

This module demonstrates:
  - Relational schema design with proper MySQL types
  - Index creation for query performance
  - CTEs, window functions, CASE WHEN, GROUP BY, HAVING
  - Subqueries and scalar comparisons
  - SQL to Pandas DataFrame pipeline
"""

import os
import pandas as pd
import mysql.connector
from mysql.connector import Error
from sqlalchemy import create_engine, text

# ── Load credentials from environment (set in .env or shell) ──────────────────
DB_CONFIG = {
    "host"    : os.getenv("DB_HOST",     "localhost"),
    "port"    : int(os.getenv("DB_PORT", "3306")),
    "user"    : os.getenv("DB_USER",     "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME",     "deliveriq"),
}


def get_connection() -> mysql.connector.MySQLConnection:
    """Return a live MySQL connection using DB_CONFIG credentials."""
    return mysql.connector.connect(**DB_CONFIG)


def get_engine():
    """Return a SQLAlchemy engine — used for fast bulk inserts via Pandas."""
    cfg = DB_CONFIG
    url = (
        f"mysql+pymysql://{cfg['user']}:{cfg['password']}"
        f"@{cfg['host']}:{cfg['port']}/{cfg['database']}"
    )
    return create_engine(url)


def create_database_if_missing() -> None:
    """Create the deliveriq schema if it does not exist yet."""
    cfg = {k: v for k, v in DB_CONFIG.items() if k != "database"}
    conn = mysql.connector.connect(**cfg)
    cur  = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}`")
    conn.commit()
    cur.close()
    conn.close()


def init_db(csv_path: str = "food_delivery_orders.csv") -> int:
    """
    Load the CSV into MySQL with a typed schema and performance indexes.
    Drops and re-creates the orders table — safe to call repeatedly.
    Returns the number of rows loaded.
    """
    df = pd.read_csv(csv_path)

    # Step 1 — Ensure the database schema exists
    create_database_if_missing()

    conn = get_connection()
    cur  = conn.cursor()

    # Step 2 — Create table with explicit MySQL types
    cur.execute("DROP TABLE IF EXISTS orders;")
    cur.execute("""
        CREATE TABLE orders (
            order_id              VARCHAR(20)        PRIMARY KEY,
            order_datetime        DATETIME,
            day_of_week           VARCHAR(10),
            hour_of_day           TINYINT UNSIGNED,
            is_weekend            TINYINT(1),
            zone                  VARCHAR(20),
            restaurant_name       VARCHAR(60),
            restaurant_type       VARCHAR(30),
            platform              VARCHAR(20),
            payment_method        VARCHAR(20),
            distance_km           DECIMAL(5,1),
            weather               VARCHAR(20),
            traffic_level         VARCHAR(20),
            order_value_inr       MEDIUMINT UNSIGNED,
            order_size            VARCHAR(10),
            partner_rating        DECIMAL(3,1),
            prep_time_mins        SMALLINT UNSIGNED,
            estimated_time_mins   SMALLINT UNSIGNED,
            actual_time_mins      SMALLINT UNSIGNED,
            delay_mins            DECIMAL(6,2),
            is_delayed            TINYINT(1),
            delay_reason          VARCHAR(30),
            customer_rating       TINYINT UNSIGNED
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)
    conn.commit()
    cur.close()

    # Step 3 — Bulk insert via SQLAlchemy + Pandas (fastest method, 500 rows/batch)
    engine = get_engine()
    df.to_sql("orders", engine, if_exists="append", index=False, chunksize=500)

    # Step 4 — Create indexes on the most-queried analytical columns
    conn = get_connection()
    cur  = conn.cursor()
    indexes = [
        "CREATE INDEX idx_zone         ON orders(zone);",
        "CREATE INDEX idx_weather      ON orders(weather);",
        "CREATE INDEX idx_delayed      ON orders(is_delayed);",
        "CREATE INDEX idx_hour         ON orders(hour_of_day);",
        "CREATE INDEX idx_rest_type    ON orders(restaurant_type);",
        "CREATE INDEX idx_traffic      ON orders(traffic_level);",
        "CREATE INDEX idx_delay_reason ON orders(delay_reason);",
    ]
    for idx_sql in indexes:
        cur.execute(idx_sql)
    conn.commit()
    cur.close()
    conn.close()
    return len(df)


def run_query(sql: str) -> pd.DataFrame:
    """Execute any SELECT statement and return a Pandas DataFrame."""
    engine = get_engine()
    with engine.connect() as conn:
        df = pd.read_sql_query(text(sql), conn)
    return df


def db_exists() -> bool:
    """Return True if the orders table exists and has rows in it."""
    try:
        conn  = get_connection()
        cur   = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM orders LIMIT 1;")
        count = cur.fetchone()[0]
        cur.close()
        conn.close()
        return count > 0
    except Error:
        return False


def test_connection() -> tuple:
    """
    Try connecting to MySQL (without requiring the database to exist yet).
    Returns (success: bool, message: str).
    """
    try:
        cfg = {k: v for k, v in DB_CONFIG.items() if k != "database"}
        conn = mysql.connector.connect(**cfg)
        conn.close()
        return True, "Connected"
    except Error as e:
        return False, str(e)


# ── Pre-built analytical queries ─────────────────────────────────────────────
# All queries use MySQL 8.0+ syntax.
# CTEs and window functions are fully supported from MySQL 8.0 onwards.

QUERIES = [

    {
        "title": "Zone performance ranking (window function)",
        "description": (
            "Ranks each city zone by average delay using RANK() window function. "
            "Shows how the East zone compares against all others in a single query."
        ),
        "sql": """SELECT
    zone,
    COUNT(*)                                          AS total_orders,
    ROUND(AVG(delay_mins), 2)                         AS avg_delay_mins,
    ROUND(SUM(is_delayed) * 100.0 / COUNT(*), 1)      AS delay_rate_pct,
    ROUND(AVG(customer_rating), 2)                    AS avg_rating,
    RANK() OVER (ORDER BY AVG(delay_mins) DESC)       AS delay_rank
FROM orders
GROUP BY zone
ORDER BY delay_rank;""",
    },

    {
        "title": "Weather severity bucketing (CASE WHEN)",
        "description": (
            "Classifies weather conditions into severity buckets and computes "
            "delay metrics per bucket — demonstrates conditional logic with CASE WHEN."
        ),
        "sql": """SELECT
    weather,
    CASE
        WHEN weather = 'Heavy Rain' THEN 'Critical'
        WHEN weather = 'Foggy'      THEN 'Moderate'
        WHEN weather = 'Light Rain' THEN 'Low'
        ELSE                             'Normal'
    END                                                  AS severity,
    COUNT(*)                                             AS orders,
    ROUND(SUM(is_delayed) * 100.0 / COUNT(*), 1)         AS delay_rate_pct,
    ROUND(AVG(delay_mins), 1)                            AS avg_delay_mins,
    ROUND(AVG(customer_rating), 2)                       AS avg_rating
FROM orders
GROUP BY weather
ORDER BY delay_rate_pct DESC;""",
    },

    {
        "title": "Peak hour delay hotspots (HAVING filter)",
        "description": (
            "Finds hours where delay rate exceeds 60% — uses HAVING to filter "
            "on aggregated values, not individual rows (a key SQL concept)."
        ),
        "sql": """SELECT
    hour_of_day,
    COUNT(*)                                          AS total_orders,
    SUM(is_delayed)                                   AS delayed_orders,
    ROUND(SUM(is_delayed) * 100.0 / COUNT(*), 1)      AS delay_rate_pct,
    ROUND(AVG(delay_mins), 1)                         AS avg_delay_mins
FROM orders
GROUP BY hour_of_day
HAVING ROUND(SUM(is_delayed) * 100.0 / COUNT(*), 1) > 60
ORDER BY delay_rate_pct DESC;""",
    },

    {
        "title": "CTE: Revenue at risk from delayed orders",
        "description": (
            "Uses a Common Table Expression (CTE) to isolate delayed orders, "
            "then aggregates revenue exposure by zone with a RANK() window — "
            "a pattern common in financial data warehouses like JPMorgan's."
        ),
        "sql": """WITH delayed_orders AS (
    SELECT
        zone,
        order_value_inr,
        delay_mins,
        customer_rating
    FROM orders
    WHERE is_delayed = 1
),
zone_risk AS (
    SELECT
        zone,
        COUNT(*)                          AS delayed_count,
        SUM(order_value_inr)              AS revenue_at_risk_inr,
        ROUND(AVG(delay_mins), 1)         AS avg_delay_mins,
        ROUND(AVG(customer_rating), 2)    AS avg_rating_on_delay
    FROM delayed_orders
    GROUP BY zone
)
SELECT
    zone,
    delayed_count,
    revenue_at_risk_inr,
    avg_delay_mins,
    avg_rating_on_delay,
    RANK() OVER (ORDER BY revenue_at_risk_inr DESC) AS risk_rank
FROM zone_risk
ORDER BY risk_rank;""",
    },

    {
        "title": "Restaurant type efficiency scorecard",
        "description": (
            "Multi-metric scorecard per restaurant type — compares prep time, "
            "delay rate, and average rating to identify which format performs "
            "best operationally."
        ),
        "sql": """SELECT
    restaurant_type,
    COUNT(*)                                          AS total_orders,
    ROUND(AVG(prep_time_mins), 1)                     AS avg_prep_mins,
    ROUND(AVG(delay_mins), 1)                         AS avg_delay_mins,
    ROUND(SUM(is_delayed) * 100.0 / COUNT(*), 1)      AS delay_rate_pct,
    ROUND(AVG(customer_rating), 2)                    AS avg_rating,
    ROUND(AVG(order_value_inr), 0)                    AS avg_order_value_inr
FROM orders
GROUP BY restaurant_type
ORDER BY delay_rate_pct ASC;""",
    },

    {
        "title": "CTE + Window: Rolling delay trend by hour",
        "description": (
            "Computes a 3-hour rolling average of delay across the day using "
            "AVG() OVER with a window frame — shows how delays compound "
            "as the day progresses."
        ),
        "sql": """WITH hourly AS (
    SELECT
        hour_of_day,
        ROUND(AVG(delay_mins), 2) AS avg_delay
    FROM orders
    GROUP BY hour_of_day
)
SELECT
    hour_of_day,
    avg_delay,
    ROUND(
        AVG(avg_delay) OVER (
            ORDER BY hour_of_day
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 2
    ) AS rolling_3hr_avg
FROM hourly
ORDER BY hour_of_day;""",
    },

    {
        "title": "Platform comparison with subquery benchmark",
        "description": (
            "Compares each platform's delay rate against the overall average "
            "using a scalar subquery — a common pattern in business intelligence "
            "and financial reporting dashboards."
        ),
        "sql": """SELECT
    platform,
    COUNT(*)                                                     AS total_orders,
    ROUND(SUM(is_delayed) * 100.0 / COUNT(*), 1)                 AS delay_rate_pct,
    ROUND(AVG(delay_mins), 1)                                    AS avg_delay_mins,
    ROUND(AVG(customer_rating), 2)                               AS avg_rating,
    ROUND(
        SUM(is_delayed) * 100.0 / COUNT(*) -
        (SELECT SUM(is_delayed) * 100.0 / COUNT(*) FROM orders),
        1
    )                                                            AS vs_overall_avg_pct
FROM orders
GROUP BY platform
ORDER BY delay_rate_pct;""",
    },

    {
        "title": "Partner rating impact on delay (bucketed)",
        "description": (
            "Groups delivery partners into rating bands and computes delay "
            "metrics — shows how lower-rated partners correlate with worse "
            "delivery performance using CASE WHEN bucketing."
        ),
        "sql": """SELECT
    CASE
        WHEN partner_rating >= 4.5 THEN '4.5-5.0  Excellent'
        WHEN partner_rating >= 4.0 THEN '4.0-4.4  Good'
        WHEN partner_rating >= 3.5 THEN '3.5-3.9  Average'
        ELSE                            'Below 3.5  Poor'
    END                                               AS partner_band,
    COUNT(*)                                          AS orders,
    ROUND(SUM(is_delayed) * 100.0 / COUNT(*), 1)      AS delay_rate_pct,
    ROUND(AVG(delay_mins), 1)                         AS avg_delay_mins,
    ROUND(AVG(customer_rating), 2)                    AS avg_cust_rating
FROM orders
GROUP BY partner_band
ORDER BY delay_rate_pct;""",
    },
]
