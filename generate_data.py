
import pandas as pd
import numpy as np
import random
import os

random.seed(42)
np.random.seed(42)

os.makedirs("data", exist_ok=True)

customers = [f"CUST{i:04d}" for i in range(1, 501)]

# 1. Subscriptions
subscriptions = pd.DataFrame({
    "customer_id": customers,
    "plan_id": [f"P{random.randint(1,3)}" for _ in customers],
    "plan_name": [random.choice(["Basic", "Standard", "Premium"]) for _ in customers],
    "start_date": pd.date_range("2025-01-01", periods=500, freq="D").astype(str),
    "billing_cycle": [random.choice(["Monthly", "Yearly"]) for _ in customers],
    "status": [random.choice(["Active", "Cancelled", "Renewed"]) for _ in customers]
})
subscriptions.to_csv("data/subscriptions.csv", index=False)

# 2. Invoices
invoices = []
for i, customer in enumerate(customers):
    for month in range(1, 4):
        invoices.append({
            "invoice_id": f"INV{i+1:04d}{month}",
            "customer_id": customer,
            "invoice_date": f"2026-{month:02d}-01",
            "period_start": f"2026-{month:02d}-01",
            "period_end": f"2026-{month:02d}-28",
            "amount": random.choice([199, 399, 599]),
            "payment_status": random.choice(["Paid", "Paid", "Pending", "Failed"])
        })

pd.DataFrame(invoices).to_csv("data/invoices.csv", index=False)

# 3. Usage Events
usage = []
for i, customer in enumerate(customers):
    for event in range(random.randint(5, 30)):
        usage.append({
            "event_id": f"EV{i+1:04d}_{event+1}",
            "customer_id": customer,
            "event_timestamp": pd.Timestamp("2026-03-01") + pd.Timedelta(days=random.randint(0, 89)),
            "event_type": random.choice(["Login", "Watch", "Download", "Search"]),
            "product_area": random.choice(["Dashboard", "Content", "Reports", "Profile"])
        })

pd.DataFrame(usage).to_csv("data/usage_events.csv", index=False)

# 4. Support Tickets
tickets = []
for i, customer in enumerate(customers):
    for ticket in range(random.randint(0, 4)):
        created = pd.Timestamp("2026-03-01") + pd.Timedelta(days=random.randint(0, 89))
        resolved = created + pd.Timedelta(hours=random.randint(1, 72))
        tickets.append({
            "ticket_id": f"TKT{i+1:04d}_{ticket+1}",
            "customer_id": customer,
            "created_at": created,
            "resolved_at": resolved if random.random() > 0.2 else None,
            "ticket_status": "Open" if random.random() < 0.2 else "Closed",
            "issue_type": random.choice(["Payment", "Technical", "Account", "Other"])
        })

pd.DataFrame(tickets).to_csv("data/support_tickets.csv", index=False)

# 5. Cancellations
cancelled_customers = random.sample(customers, 100)

cancellations = pd.DataFrame({
    "customer_id": cancelled_customers,
    "cancellation_date": [
        pd.Timestamp("2026-03-01") + pd.Timedelta(days=random.randint(0, 89))
        for _ in cancelled_customers
    ],
    "reason": [
        random.choice(["High Price", "Low Usage", "Technical Issues", "Other"])
        for _ in cancelled_customers
    ]
})
cancellations.to_csv("data/cancellations.csv", index=False)

print("All five datasets generated successfully!")
