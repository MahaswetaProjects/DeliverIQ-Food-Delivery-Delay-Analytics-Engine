"""
generate_data.py
Generates a realistic synthetic dataset of 5,000 food delivery orders.
Mirrors real patterns: rain causes delays, Friday evenings are chaotic,
cloud kitchens are faster, distant zones have higher delays.

Run: python generate_data.py
Output: food_delivery_orders.csv
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random

np.random.seed(42)
random.seed(42)

N = 5000

# ── Reference data ────────────────────────────────────────────────────────────
RESTAURANTS = {
    "Cloud Kitchen": ["FreshBox Kitchen", "QuickBite Hub", "MealCraft", "DailyDish", "TastyBox"],
    "Fast Food"    : ["BurgerZone", "FriesKing", "SnackStreet", "CrunchBite", "QuickGrill"],
    "Cafe"         : ["Brewnote Cafe", "The Brew Room", "CupCraft", "BeanBar", "Mocha House"],
    "Casual Dining": ["SpiceGarden", "TasteHaven", "FoodCourt Express", "Grillhouse", "WokWay"],
    "Fine Dining"  : ["Le Jardin", "The Grand Table", "Saffron Lounge", "Dine Elite", "Prestige Kitchen"],
}
ZONES      = ["North", "South", "East", "West", "Central"]
WEATHERS   = ["Clear", "Light Rain", "Heavy Rain", "Foggy"]
PLATFORMS  = ["Swiggy", "Zomato", "Direct App"]
PAYMENTS   = ["UPI", "Card", "Cash", "Wallet"]

# ── Base prep times by restaurant type (minutes) ──────────────────────────────
BASE_PREP = {
    "Cloud Kitchen": 12, "Fast Food": 8, "Cafe": 10,
    "Casual Dining": 20, "Fine Dining": 30,
}

# ── Weather delay multiplier ──────────────────────────────────────────────────
WEATHER_MULT = {"Clear": 1.0, "Light Rain": 1.25, "Heavy Rain": 1.65, "Foggy": 1.35}

# ── Zone distance range (km) ──────────────────────────────────────────────────
ZONE_DIST = {
    "Central": (1.0, 4.0), "North": (3.0, 9.0),
    "South"  : (3.5, 10.0), "East": (4.0, 12.0), "West": (4.0, 11.0),
}

# ── Traffic level by hour ─────────────────────────────────────────────────────
def traffic_by_hour(hour):
    if hour in [8, 9, 18, 19, 20]:    return np.random.choice(["High","Very High"], p=[0.4, 0.6])
    elif hour in [12, 13, 21, 22]:    return np.random.choice(["Medium","High"],    p=[0.5, 0.5])
    elif hour in range(0, 7):          return "Low"
    else:                              return np.random.choice(["Low","Medium"],     p=[0.4, 0.6])

TRAFFIC_MULT = {"Low": 1.0, "Medium": 1.15, "High": 1.35, "Very High": 1.6}

# ── Generate orders ───────────────────────────────────────────────────────────
records = []
start_date = datetime(2024, 1, 1)

for i in range(N):
    # Time
    days_offset = random.randint(0, 364)
    hour_weights = [3,4,6,8,7,5,6,7,9,10,10,8,8,6,7,6]
    hour_weights = [w/sum(hour_weights) for w in hour_weights]
    hour        = np.random.choice(range(8, 24), p=hour_weights)
    minute      = random.randint(0, 59)
    order_dt    = start_date + timedelta(days=days_offset, hours=int(hour), minutes=minute)
    day_of_week = order_dt.strftime("%A")
    is_weekend  = day_of_week in ["Saturday","Sunday"]

    # Location & restaurant
    zone        = random.choice(ZONES)
    rest_type   = np.random.choice(
        list(RESTAURANTS.keys()),
        p=[0.30, 0.25, 0.15, 0.20, 0.10]
    )
    restaurant  = random.choice(RESTAURANTS[rest_type])
    dist_range  = ZONE_DIST[zone]
    distance_km = round(np.random.uniform(*dist_range), 1)

    # Context
    weather     = np.random.choice(
        WEATHERS,
        p=[0.60, 0.22, 0.10, 0.08]
    )
    traffic     = traffic_by_hour(hour)
    platform    = np.random.choice(PLATFORMS, p=[0.45, 0.40, 0.15])
    payment     = np.random.choice(PAYMENTS,  p=[0.50, 0.25, 0.15, 0.10])
    order_value = round(np.random.choice([
        np.random.uniform(80, 200),
        np.random.uniform(200, 500),
        np.random.uniform(500, 1500),
    ], p=[0.30, 0.50, 0.20]), 0)
    order_size  = "Small" if order_value < 200 else "Medium" if order_value < 600 else "Large"

    # Delivery partner rating (better-rated partners are faster)
    partner_rating = round(np.random.choice([3.0,3.5,4.0,4.5,5.0], p=[0.05,0.15,0.30,0.35,0.15]), 1)

    # Prep time
    prep_base   = BASE_PREP[rest_type]
    prep_noise  = np.random.normal(0, 3)
    weekend_add = 5 if is_weekend else 0
    hour_add    = 8 if hour in [13,14,19,20,21] else 0
    prep_time   = max(5, round(prep_base + prep_noise + weekend_add + hour_add))

    # Estimated delivery time (what app shows)
    speed_kph   = 15  # avg delivery speed
    travel_est  = (distance_km / speed_kph) * 60
    est_total   = round(prep_time + travel_est + 3)   # 3 min buffer

    # Actual delivery time (reality)
    w_mult      = WEATHER_MULT[weather]
    t_mult      = TRAFFIC_MULT[traffic]
    partner_mult= 1.0 + (5.0 - partner_rating) * 0.05   # lower rating = slower
    actual_travel = travel_est * w_mult * t_mult * partner_mult
    actual_noise  = np.random.normal(0, 4)
    actual_total  = max(10, round(prep_time + actual_travel + actual_noise))

    # Delay
    delay_mins  = actual_total - est_total
    is_delayed  = delay_mins > 5

    # Delay root cause
    if not is_delayed:
        delay_reason = "None"
    elif weather in ["Heavy Rain","Foggy"] and delay_mins > 15:
        delay_reason = "Weather"
    elif traffic in ["High","Very High"] and delay_mins > 10:
        delay_reason = "Traffic"
    elif prep_time > 25:
        delay_reason = "Restaurant"
    elif partner_rating < 3.5:
        delay_reason = "Delivery Partner"
    else:
        delay_reason = "Traffic"

    # Customer rating (inversely correlated with delay)
    if delay_mins <= 0:
        cust_rating = np.random.choice([4, 5], p=[0.3, 0.7])
    elif delay_mins <= 10:
        cust_rating = np.random.choice([3, 4, 5], p=[0.2, 0.5, 0.3])
    elif delay_mins <= 20:
        cust_rating = np.random.choice([2, 3, 4], p=[0.3, 0.5, 0.2])
    else:
        cust_rating = np.random.choice([1, 2, 3], p=[0.4, 0.4, 0.2])

    records.append({
        "order_id"          : f"ORD{i+1:05d}",
        "order_datetime"    : order_dt.strftime("%Y-%m-%d %H:%M"),
        "day_of_week"       : day_of_week,
        "hour_of_day"       : hour,
        "is_weekend"        : int(is_weekend),
        "zone"              : zone,
        "restaurant_name"   : restaurant,
        "restaurant_type"   : rest_type,
        "platform"          : platform,
        "payment_method"    : payment,
        "distance_km"       : distance_km,
        "weather"           : weather,
        "traffic_level"     : traffic,
        "order_value_inr"   : int(order_value),
        "order_size"        : order_size,
        "partner_rating"    : partner_rating,
        "prep_time_mins"    : prep_time,
        "estimated_time_mins": est_total,
        "actual_time_mins"  : actual_total,
        "delay_mins"        : delay_mins,
        "is_delayed"        : int(is_delayed),
        "delay_reason"      : delay_reason,
        "customer_rating"   : cust_rating,
    })

df = pd.DataFrame(records)
df.to_csv("food_delivery_orders.csv", index=False)

print(f"Dataset generated: {len(df)} orders")
print(f"\nDelay rate       : {df['is_delayed'].mean():.1%}")
print(f"Avg delay (all)  : {df['delay_mins'].mean():.1f} mins")
print(f"Avg delay (late) : {df[df['is_delayed']==1]['delay_mins'].mean():.1f} mins")
print(f"\nDelay by weather:")
print(df.groupby('weather')['is_delayed'].mean().sort_values(ascending=False).map('{:.1%}'.format))
print(f"\nDelay by zone:")
print(df.groupby('zone')['delay_mins'].mean().sort_values(ascending=False).round(1))
