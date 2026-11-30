
import pandas as pd
import os

DATA_DIR = "data"
OUTPUT_DIR = "data/processed"

os.makedirs(OUTPUT_DIR, exist_ok=True)

print("Starting data cleaning...")

files = {
    "subscriptions": "subscriptions.csv",
    "invoices": "invoices.csv",
    "usage": "usage_events.csv",
    "support": "support_tickets.csv",
    "cancellations": "cancellations.csv"
}

data = {}

for name, filename in files.items():
    data[name] = pd.read_csv(
        os.path.join(DATA_DIR, filename)
    )
    print(f"{name}: {len(data[name])} records loaded")

# Normalize customer IDs
for name, df in data.items():
    if "customer_id" in df.columns:
        df["customer_id"] = (
            df["customer_id"]
            .astype("string")
            .str.strip()
            .str.upper()
        )

# Remove duplicate records
for name, df in data.items():
    before = len(df)
    df.drop_duplicates(inplace=True)
    print(f"{name}: {before - len(df)} duplicate rows removed")

# Validate dates
date_columns = {
    "subscriptions": ["start_date"],
    "invoices": ["invoice_date", "period_start", "period_end"],
    "usage": ["event_timestamp"],
    "support": ["created_at", "resolved_at"],
    "cancellations": ["cancellation_date"]
}

for name, columns in date_columns.items():
    for col in columns:
        data[name][col] = pd.to_datetime(
            data[name][col], errors="coerce"
        )

# Save cleaned datasets
for name, df in data.items():
    df.to_csv(
        f"{OUTPUT_DIR}/{name}_clean.csv",
        index=False
    )

# Customer reconciliation summary
all_customers = set()

for df in data.values():
    all_customers.update(
        df["customer_id"].dropna().unique()
    )

print("\nDATA CLEANING COMPLETED")
print("Unique customer IDs across sources:", len(all_customers))
print("Cleaned datasets saved in:", OUTPUT_DIR)
