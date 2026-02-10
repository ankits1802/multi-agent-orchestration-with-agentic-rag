"""
Sample Sales Data Generator
============================
Generates a realistic synthetic sales dataset with seasonal patterns,
regional variation, and intentional anomalies for demo purposes.

Run:  python generate_sample_data.py
Output: sample_sales.csv  (in the same directory)
"""

import os
import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
NUM_ROWS = 5000
START_DATE = datetime(2025, 1, 1)
END_DATE = datetime(2025, 12, 31)
OUTPUT_PATH = Path(__file__).parent / "sample_sales.csv"
SEED = 42

# Master data
PRODUCTS = {
    "Electronics": {
        "Laptop": (800, 1500),
        "Smartphone": (400, 1200),
        "Tablet": (250, 800),
        "Headphones": (30, 300),
        "Smartwatch": (150, 500),
        "Monitor": (200, 700),
    },
    "Clothing": {
        "T-Shirt": (15, 50),
        "Jeans": (40, 120),
        "Jacket": (60, 250),
        "Sneakers": (50, 200),
        "Dress": (30, 150),
    },
    "Home & Kitchen": {
        "Blender": (30, 150),
        "Coffee Maker": (50, 300),
        "Vacuum Cleaner": (100, 500),
        "Air Purifier": (80, 400),
        "Cookware Set": (40, 200),
    },
    "Sports": {
        "Running Shoes": (60, 200),
        "Yoga Mat": (15, 60),
        "Dumbbell Set": (30, 150),
        "Bicycle": (200, 800),
        "Tennis Racket": (25, 150),
    },
    "Books": {
        "Fiction Novel": (8, 25),
        "Technical Manual": (20, 80),
        "Self-Help Book": (10, 30),
        "Textbook": (30, 120),
        "Cookbook": (15, 40),
    },
}

REGIONS = ["North", "South", "East", "West"]
CHANNELS = ["Online", "Retail", "Wholesale"]
CUSTOMER_SEGMENTS = ["Consumer", "Corporate", "Government"]
PAYMENT_METHODS = ["Credit Card", "Debit Card", "UPI", "Cash", "Bank Transfer"]

# Seasonal multipliers by month (1=Jan .. 12=Dec)
SEASONAL = {
    1: 0.85, 2: 0.80, 3: 0.90, 4: 0.95, 5: 1.00, 6: 1.05,
    7: 1.00, 8: 0.95, 9: 1.05, 10: 1.10, 11: 1.25, 12: 1.40,
}

# Region weights (some regions sell more)
REGION_WEIGHTS = {"North": 0.30, "South": 0.25, "East": 0.25, "West": 0.20}

# Intentional anomalies
ANOMALIES = [
    # (month, region, category, multiplier, description)
    (3, "South", "Electronics", 0.55, "Supply chain disruption"),
    (6, "West", "Clothing", 0.60, "Warehouse flooding"),
    (9, "East", "Sports", 1.80, "Festival season surge"),
    (11, "North", "Electronics", 1.50, "Black Friday effect"),
    (7, "South", "Home & Kitchen", 0.65, "Logistics delay"),
]


def generate_data() -> pd.DataFrame:
    """Generate synthetic sales data."""
    random.seed(SEED)
    np.random.seed(SEED)

    records = []
    order_id_counter = 10001

    # Generate date range
    date_range = pd.date_range(START_DATE, END_DATE, freq="D")

    for _ in range(NUM_ROWS):
        # Random date (weighted towards weekdays)
        date = random.choice(date_range)
        month = date.month

        # Select region (weighted)
        region = random.choices(
            list(REGION_WEIGHTS.keys()),
            weights=list(REGION_WEIGHTS.values()),
        )[0]

        # Select category and product
        category = random.choice(list(PRODUCTS.keys()))
        product_name = random.choice(list(PRODUCTS[category].keys()))
        price_range = PRODUCTS[category][product_name]

        # Base price with some randomness
        unit_price = round(
            random.uniform(price_range[0], price_range[1]), 2
        )

        # Quantity (higher-priced items typically sell fewer units)
        if unit_price > 500:
            quantity = random.choices([1, 2, 3], weights=[0.7, 0.2, 0.1])[0]
        elif unit_price > 100:
            quantity = random.choices([1, 2, 3, 4, 5], weights=[0.3, 0.3, 0.2, 0.1, 0.1])[0]
        else:
            quantity = random.randint(1, 10)

        # Apply seasonal multiplier
        seasonal_mult = SEASONAL.get(month, 1.0)

        # Apply anomaly multiplier if applicable
        anomaly_mult = 1.0
        for a_month, a_region, a_cat, a_mult, _ in ANOMALIES:
            if month == a_month and region == a_region and category == a_cat:
                anomaly_mult = a_mult
                break

        # Calculate revenue
        revenue = round(unit_price * quantity * seasonal_mult * anomaly_mult, 2)

        # Cost (60-85% of revenue depending on category)
        cost_ratio = {
            "Electronics": 0.70,
            "Clothing": 0.60,
            "Home & Kitchen": 0.65,
            "Sports": 0.62,
            "Books": 0.45,
        }.get(category, 0.65)
        cost = round(revenue * (cost_ratio + random.uniform(-0.05, 0.05)), 2)
        profit = round(revenue - cost, 2)

        # Other fields
        channel = random.choices(
            CHANNELS, weights=[0.45, 0.35, 0.20]
        )[0]
        customer_segment = random.choices(
            CUSTOMER_SEGMENTS, weights=[0.55, 0.30, 0.15]
        )[0]
        payment_method = random.choice(PAYMENT_METHODS)

        # Customer ID
        customer_id = f"CUST-{random.randint(1000, 5000)}"

        records.append({
            "order_id": f"ORD-{order_id_counter}",
            "date": date.strftime("%Y-%m-%d"),
            "product_name": product_name,
            "category": category,
            "region": region,
            "channel": channel,
            "quantity": quantity,
            "unit_price": unit_price,
            "revenue": revenue,
            "cost": cost,
            "profit": profit,
            "customer_id": customer_id,
            "customer_segment": customer_segment,
            "payment_method": payment_method,
        })
        order_id_counter += 1

    df = pd.DataFrame(records)
    df = df.sort_values("date").reset_index(drop=True)
    return df


if __name__ == "__main__":
    print("Generating sample sales data...")
    df = generate_data()
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Generated {len(df)} records → {OUTPUT_PATH}")
    print(f"\nColumns: {list(df.columns)}")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    print(f"Categories: {df['category'].nunique()}")
    print(f"Products: {df['product_name'].nunique()}")
    print(f"Regions: {df['region'].unique().tolist()}")
    print(f"Total Revenue: ${df['revenue'].sum():,.2f}")
