
import pandas as pd
import os

print("Building customer-period analytics...")

BASE = "data/processed"
OUT = "data/processed"

# Load cleaned datasets
subs = pd.read_csv(f"{BASE}/subscriptions_clean.csv")
invoices = pd.read_csv(f"{BASE}/invoices_clean.csv")
usage = pd.read_csv(f"{BASE}/usage_clean.csv")
tickets = pd.read_csv(f"{BASE}/support_clean.csv")
cancellations = pd.read_csv(f"{BASE}/cancellations_clean.csv")

# Convert dates
for col in ["period_start", "period_end"]:
    invoices[col] = pd.to_datetime(invoices[col], errors="coerce")

usage["event_timestamp"] = pd.to_datetime(
    usage["event_timestamp"], errors="coerce"
)

tickets["created_at"] = pd.to_datetime(
    tickets["created_at"], errors="coerce"
)
tickets["resolved_at"] = pd.to_datetime(
    tickets["resolved_at"], errors="coerce"
)

cancellations["cancellation_date"] = pd.to_datetime(
    cancellations["cancellation_date"], errors="coerce"
)

# Sort invoice records
invoices = invoices.sort_values(
    ["customer_id", "period_start"]
).reset_index(drop=True)

# Attach subscription details
master = invoices.merge(
    subs[[
        "customer_id", "plan_name",
        "billing_cycle", "start_date", "status"
    ]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# Attach cancellation dates
master = master.merge(
    cancellations[["customer_id", "cancellation_date"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# Calculate usage indicators
usage_rows = master[
    ["invoice_id", "customer_id", "period_start", "period_end"]
].merge(usage, on="customer_id", how="left")

usage_rows = usage_rows[
    (usage_rows["event_timestamp"] >= usage_rows["period_start"]) &
    (usage_rows["event_timestamp"] < usage_rows["period_end"] + pd.Timedelta(days=1))
]

usage_metrics = usage_rows.groupby("invoice_id").agg(
    usage_events=("event_id", "nunique"),
    active_days=("event_timestamp",
                 lambda x: x.dt.date.nunique()),
    last_activity=("event_timestamp", "max")
).reset_index()

master = master.merge(
    usage_metrics, on="invoice_id", how="left"
)

# Calculate support indicators
ticket_rows = master[
    ["invoice_id", "customer_id", "period_start", "period_end"]
].merge(tickets, on="customer_id", how="left")

ticket_rows = ticket_rows[
    (ticket_rows["created_at"] >= ticket_rows["period_start"]) &
    (ticket_rows["created_at"] < ticket_rows["period_end"] + pd.Timedelta(days=1))
]

ticket_rows["resolution_hours"] = (
    ticket_rows["resolved_at"] - ticket_rows["created_at"]
).dt.total_seconds() / 3600

support_metrics = ticket_rows.groupby("invoice_id").agg(
    ticket_count=("ticket_id", "nunique"),
    unresolved_tickets=("resolved_at", lambda x: x.isna().sum()),
    avg_resolution_hours=("resolution_hours", "mean")
).reset_index()

master = master.merge(
    support_metrics, on="invoice_id", how="left"
)

# Fill missing activity counts
for col in [
    "usage_events", "active_days",
    "ticket_count", "unresolved_tickets"
]:
    master[col] = master[col].fillna(0).astype(int)

# Days since last usage at the end of the billing period
master["days_since_last_activity"] = (
    master["period_end"] - master["last_activity"]
).dt.days

# Determine observed renewal evidence
master["next_payment_status"] = (
    master.groupby("customer_id")["payment_status"].shift(-1)
)

master["has_next_invoice"] = (
    master.groupby("customer_id")["invoice_id"].shift(-1).notna()
)

# Cancellation must occur inside this billing period
master["cancelled_in_period"] = (
    master["cancellation_date"].notna() &
    (master["cancellation_date"] >= master["period_start"]) &
    (master["cancellation_date"] <= master["period_end"])
)

master["renewal_outcome"] = "Not Yet Observed"

master.loc[
    master["cancelled_in_period"],
    "renewal_outcome"
] = "Cancelled"

master.loc[
    (~master["cancelled_in_period"]) &
    master["has_next_invoice"] &
    (master["next_payment_status"] == "Paid"),
    "renewal_outcome"
] = "Renewed"

# Transparent review groups
def review_group(row):
    reasons = []

    if row["active_days"] < 3:
        reasons.append("Low usage")

    if row["unresolved_tickets"] > 0:
        reasons.append("Unresolved support")

    if row["payment_status"] in ["Pending", "Failed"]:
        reasons.append("Payment review")

    if reasons:
        return " | ".join(reasons)

    return "No Immediate Flag"

master["review_group"] = master.apply(
    review_group, axis=1
)

# Save final dataset
master.to_csv(
    f"{OUT}/customer_period_summary.csv",
    index=False
)

print("\nCUSTOMER ANALYTICS COMPLETED")
print("Customer-period records:", len(master))
print("\nRenewal outcomes:")
print(master["renewal_outcome"].value_counts())
print("\nReview groups:")
print(master["review_group"].value_counts())
print("\nSaved customer_period_summary.csv")
