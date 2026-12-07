import subprocess
import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

import dashboard_data as dd

ROOT = Path(__file__).parent

st.set_page_config(page_title="Mbao Furniture dashboard", layout="wide")


@st.cache_resource
def ensure_database():
    """On a fresh server there is no database yet, so build the demo data and run the pipeline once."""
    if not dd.DB_PATH.exists():
        with st.spinner("First start: building the demo database (about 10 seconds)..."):
            for script in ["make_dummy_data.py", "pipeline.py"]:
                subprocess.run([sys.executable, script], cwd=ROOT, check=True)
    return True


@st.cache_data(ttl=600)
def get_sales():
    return dd.load_sales()


@st.cache_data(ttl=600)
def get_quality():
    return dd.load_quality()


ensure_database()
sales = get_sales()

st.title("Mbao Furniture: sales dashboard")
st.caption(f"{sales['date'].min():%d %b %Y} to {sales['date'].max():%d %b %Y}  |  {len(sales):,} order lines")

# ---- filters -------------------------------------------------------------
st.sidebar.header("Filters")
all_cities = sorted(sales["city"].unique())
all_categories = sorted(sales["category"].unique())
cities = st.sidebar.multiselect("City", all_cities, default=all_cities)
categories = st.sidebar.multiselect("Category", all_categories, default=all_categories)
first, last = sales["date"].min().date(), sales["date"].max().date()
picked = st.sidebar.date_input("Dates", value=(first, last), min_value=first, max_value=last)
start, end = picked if isinstance(picked, (tuple, list)) and len(picked) == 2 else (first, last)

view = dd.filter_sales(sales, cities, categories, start, end)
if view.empty:
    st.warning("No orders match these filters.")
    st.stop()

# ---- headline numbers ----------------------------------------------------
k = dd.kpis(view)
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Revenue (million TZS)", f"{k['revenue'] / 1e6:,.1f}")
c2.metric("Completed orders", f"{k['orders']:,}")
c3.metric("Average order (TZS)", f"{k['average_order']:,.0f}")
c4.metric("Units sold", f"{k['units']:,}")
c5.metric("Refunded (million TZS)", f"{k['refunded'] / 1e6:,.1f}")

tab_sales, tab_products, tab_payments, tab_quality = st.tabs(
    ["Sales", "Products", "Payments", "Data quality"])

# ---- tab 1: sales --------------------------------------------------------
with tab_sales:
    st.subheader("Revenue per day")
    fig = px.bar(dd.daily_revenue(view), x="date", y="revenue", labels={"date": "", "revenue": "TZS"})
    st.plotly_chart(fig)

    left, right = st.columns(2)
    with left:
        st.subheader("Revenue by city")
        fig = px.bar(dd.revenue_by(view, "city"), x="revenue", y="city", orientation="h",
                     labels={"revenue": "TZS", "city": ""})
        fig.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig)
    with right:
        st.subheader("Revenue by category")
        fig = px.bar(dd.revenue_by(view, "category"), x="revenue", y="category", orientation="h",
                     labels={"revenue": "TZS", "category": ""})
        fig.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig)

# ---- tab 2: products -----------------------------------------------------
with tab_products:
    rank_by = st.radio("Rank products by", ["revenue", "units"], horizontal=True)
    top_n = st.slider("How many products", 3, 15, 8)
    top = dd.top_products(view, by=rank_by, n=top_n)
    fig = px.bar(top, x=rank_by, y="product", orientation="h", labels={"product": ""})
    fig.update_yaxes(categoryorder="total ascending")
    st.plotly_chart(fig)
    st.dataframe(top, hide_index=True)

# ---- tab 3: payments -----------------------------------------------------
with tab_payments:
    gaps = dd.payment_gaps(view)
    a, b = st.columns(2)
    a.metric("Orders paid less than their total", f"{k['short_paid_orders']:,}")
    b.metric("Money still missing (TZS)", f"{k['short_paid_amount']:,.0f}")

    st.write("The biggest gaps, to follow up with customers:")
    st.dataframe(gaps.head(20), hide_index=True)

    st.download_button(
        label=f"Download all {len(gaps):,} short-paid orders (CSV)",
        data=gaps.to_csv(index=False).encode("utf-8"),
        file_name="short_paid_orders.csv",
        mime="text/csv",
    )

# ---- tab 4: data quality -------------------------------------------------
with tab_quality:
    quality = get_quality()
    last_run = quality["runs"].iloc[0]
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Last run", str(last_run["status"]).upper())
    q2.metric("Rows read", f"{int(last_run['rows_read']):,}")
    q3.metric("Rows set aside", f"{int(last_run['rows_rejected']):,}")
    q4.metric("Payments held back", f"{quality['held_payments']:,}")

    st.subheader("Why rows were set aside")
    fig = px.bar(quality["rejects"], x="rows", y="reason", orientation="h", labels={"reason": ""})
    fig.update_yaxes(categoryorder="total ascending")
    st.plotly_chart(fig)

    st.subheader("Quality checks (last run)")
    checks = quality["checks"].copy()
    checks["result"] = checks["passed"].map({1: "pass", 0: "FAIL"})
    st.dataframe(checks[["name", "result", "detail"]], hide_index=True)
    st.subheader("Run history")
    st.dataframe(quality["runs"], hide_index=True)

st.caption("Revenue counts completed orders only. Rows that failed a quality rule are never deleted; "
           "they are listed under Data quality.")