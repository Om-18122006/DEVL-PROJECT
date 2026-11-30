
import streamlit as st
import pandas as pd
import plotly.express as px
import os

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="Subscription Churn Analytics",
    page_icon="📊",
    layout="wide"
)

# ---------------- LOAD DATA ----------------

FILE = "data/processed/customer_period_summary.csv"

@st.cache_data
def load_data():
    df = pd.read_csv(FILE)

    for col in ["period_start", "period_end",
                "start_date", "cancellation_date",
                "last_activity"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    return df

st.title("📊 Subscription Churn & Engagement Investigation")
st.caption("Customer subscription analytics and renewal investigation")

if not os.path.exists(FILE):
    st.error("Customer analytics dataset not found. Run the analytics script first.")
    st.stop()

df = load_data()

# ---------------- SIDEBAR FILTERS ----------------

st.sidebar.title("Dashboard Filters")

plans = sorted(df["plan_name"].dropna().unique())
selected_plans = st.sidebar.multiselect(
    "Subscription Plan",
    plans,
    default=plans
)

outcomes = sorted(df["renewal_outcome"].dropna().unique())
selected_outcomes = st.sidebar.multiselect(
    "Renewal Outcome",
    outcomes,
    default=outcomes
)

groups = sorted(df["review_group"].dropna().unique())
selected_groups = st.sidebar.multiselect(
    "Review Group",
    groups,
    default=groups
)

filtered = df[
    df["plan_name"].isin(selected_plans)
    & df["renewal_outcome"].isin(selected_outcomes)
    & df["review_group"].isin(selected_groups)
].copy()

# ---------------- KPI SECTION ----------------

st.subheader("Service Performance Overview")

total_periods = len(filtered)
total_customers = filtered["customer_id"].nunique()

renewed = (filtered["renewal_outcome"] == "Renewed").sum()
cancelled = (filtered["renewal_outcome"] == "Cancelled").sum()
not_observed = (
    filtered["renewal_outcome"] == "Not Yet Observed"
).sum()

observed = renewed + cancelled

observed_share = (
    renewed / observed * 100 if observed else 0
)

c1, c2, c3, c4 = st.columns(4)

c1.metric("Unique Customers", f"{total_customers:,}")
c2.metric("Customer Periods", f"{total_periods:,}")
c3.metric("Renewed Periods", f"{renewed:,}")
c4.metric("Cancelled Periods", f"{cancelled:,}")

c5, c6, c7 = st.columns(3)

c5.metric("Not Yet Observed", f"{not_observed:,}")
c6.metric("Observed Renewal Share", f"{observed_share:.1f}%")
c7.metric(
    "Usage Events",
    f"{filtered['usage_events'].sum():,}"
)

st.caption(
    "Observed renewal share = renewed records / "
    "(renewed + cancelled records). It is not a predictive churn rate."
)

st.divider()

# ---------------- OUTCOME ANALYSIS ----------------

st.subheader("Renewal Outcome Analysis")

outcome_counts = (
    filtered["renewal_outcome"]
    .value_counts()
    .rename_axis("Outcome")
    .reset_index(name="Records")
)

fig1 = px.pie(
    outcome_counts,
    names="Outcome",
    values="Records",
    hole=0.45,
    title="Customer-Period Outcome Distribution"
)

st.plotly_chart(fig1, use_container_width=True)

# ---------------- ENGAGEMENT ANALYSIS ----------------

st.subheader("Customer Engagement Analysis")

col1, col2 = st.columns(2)

with col1:
    fig2 = px.histogram(
        filtered,
        x="active_days",
        color="renewal_outcome",
        title="Active Days by Observed Outcome",
        barmode="group"
    )
    st.plotly_chart(fig2, use_container_width=True)

with col2:
    fig3 = px.box(
        filtered,
        x="plan_name",
        y="usage_events",
        color="plan_name",
        title="Usage Events by Subscription Plan"
    )
    st.plotly_chart(fig3, use_container_width=True)

# ---------------- SUPPORT ANALYSIS ----------------

st.subheader("Customer Support Analysis")

col3, col4 = st.columns(2)


with col3:
    support_counts = filtered.groupby(
        "renewal_outcome",
        as_index=False
    )["ticket_count"].sum()

    fig4 = px.bar(
        support_counts,
        x="renewal_outcome",
        y="ticket_count",
        color="renewal_outcome",
        title="Support Tickets by Outcome",
        labels={
            "renewal_outcome": "Renewal Outcome",
            "ticket_count": "Total Support Tickets"
        }
    )

    st.plotly_chart(fig4, use_container_width=True)


with col4:
    support = filtered.groupby(
        "renewal_outcome", as_index=False
    )["unresolved_tickets"].sum()

    fig5 = px.bar(
        support,
        x="renewal_outcome",
        y="unresolved_tickets",
        color="renewal_outcome",
        title="Unresolved Support Tickets"
    )
    st.plotly_chart(fig5, use_container_width=True)

# ---------------- COHORT ANALYSIS ----------------

st.subheader("Billing Period Analysis")

cohort = filtered.groupby(
    ["period_start", "renewal_outcome"]
).size().reset_index(name="Records")

fig6 = px.bar(
    cohort,
    x="period_start",
    y="Records",
    color="renewal_outcome",
    barmode="group",
    title="Outcomes Across Billing Periods"
)

st.plotly_chart(fig6, use_container_width=True)

# ---------------- REVIEW GROUPS ----------------

st.subheader("Customer Risk-Review Groups")

risk = filtered["review_group"].value_counts().reset_index()
risk.columns = ["Review Group", "Records"]

fig7 = px.bar(
    risk,
    x="Records",
    y="Review Group",
    orientation="h",
    title="Records Requiring Further Investigation"
)

st.plotly_chart(fig7, use_container_width=True)

st.info(
    "Review groups are descriptive indicators for human review. "
    "They do not predict cancellation with certainty."
)

# ---------------- CUSTOMER DETAILS ----------------

st.subheader("Customer-Period Details")

columns = [
    "customer_id",
    "plan_name",
    "period_start",
    "period_end",
    "usage_events",
    "active_days",
    "ticket_count",
    "unresolved_tickets",
    "payment_status",
    "renewal_outcome",
    "review_group"
]

available = [c for c in columns if c in filtered.columns]

st.dataframe(
    filtered[available],
    use_container_width=True,
    hide_index=True
)

# ---------------- DOWNLOAD ----------------

st.download_button(
    "Download Filtered Analytics CSV",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="subscription_analytics.csv",
    mime="text/csv"
)

st.success("Subscription analytics dashboard loaded successfully!")
