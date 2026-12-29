from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Olist Analytics Dashboard",
    page_icon="📊",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "olist_analytics.duckdb"


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

@st.cache_resource
def get_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"DuckDB database not found: {DB_PATH}")
    return duckdb.connect(str(DB_PATH), read_only=True)


@st.cache_data(ttl=300)
def load_data():
    con = get_connection()

    sales = con.execute("""
        SELECT *
        FROM mart_daily_sales
        ORDER BY order_date
    """).df()

    categories = con.execute("""
        SELECT *
        FROM mart_product_category_performance
        ORDER BY item_revenue DESC
    """).df()

    sellers = con.execute("""
        SELECT *
        FROM mart_seller_performance
        ORDER BY item_revenue DESC
    """).df()

    # Order-level customer data is loaded separately so customer counts
    # are calculated with customer_unique_id rather than summed daily KPIs.
    customer_orders = con.execute("""
        SELECT
            customer_unique_id,
            order_purchase_timestamp,
            gross_order_value,
            average_review_score
        FROM stg_fact_orders
        WHERE customer_unique_id IS NOT NULL
    """).df()

    # A customer can have more than one customer_id. Select the most
    # frequently recorded state/city for each unique customer.
    customer_geography = con.execute("""
        SELECT
            customer_unique_id,
            mode(customer_state) AS customer_state,
            mode(customer_city) AS customer_city
        FROM stg_dim_customers
        WHERE customer_unique_id IS NOT NULL
        GROUP BY customer_unique_id
    """).df()

    return sales, categories, sellers, customer_orders, customer_geography


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

try:
    sales, categories, sellers, customer_orders, customer_geography = load_data()
except Exception as error:
    st.error(f"Unable to load analytics data: {error}")
    st.stop()

if sales.empty or categories.empty or sellers.empty:
    st.error("One or more Gold analytics tables are empty.")
    st.stop()


# --------------------------------------------------
# SIDEBAR AND DATE FILTER
# --------------------------------------------------

st.sidebar.title("Olist Analytics")
st.sidebar.caption("Azure Lakehouse Platform")
st.sidebar.markdown("---")

min_date = sales["order_date"].min().date()
max_date = sales["order_date"].max().date()

st.sidebar.subheader("Sales Date Filter")
date_range = st.sidebar.date_input(
    "Select date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date = end_date = date_range[0]

filtered_sales = sales[
    (sales["order_date"].dt.date >= start_date)
    & (sales["order_date"].dt.date <= end_date)
].copy()

if filtered_sales.empty:
    st.warning("No sales data available for this date range.")
    st.stop()

customer_orders["order_purchase_timestamp"] = pd.to_datetime(
    customer_orders["order_purchase_timestamp"]
)
filtered_customer_orders = customer_orders[
    (customer_orders["order_purchase_timestamp"].dt.date >= start_date)
    & (customer_orders["order_purchase_timestamp"].dt.date <= end_date)
].copy()

customer_summary = (
    filtered_customer_orders
    .groupby("customer_unique_id", as_index=False)
    .agg(
        order_count=("customer_unique_id", "size"),
        customer_revenue=("gross_order_value", "sum"),
        average_review_score=("average_review_score", "mean")
    )
    .merge(customer_geography, on="customer_unique_id", how="left")
)

if not customer_summary.empty:
    customer_summary["customer_state"] = (
        customer_summary["customer_state"].fillna("Unknown")
    )
    customer_summary["customer_city"] = (
        customer_summary["customer_city"].fillna("Unknown")
    )

# Customer metrics are calculated from distinct customer identities
# within the selected purchase-date range.
total_customers = customer_summary["customer_unique_id"].nunique()
repeat_customers = int((customer_summary["order_count"] > 1).sum())
repeat_customer_rate = (
    repeat_customers / total_customers * 100 if total_customers else 0
)
average_orders_per_customer = (
    customer_summary["order_count"].mean() if total_customers else 0
)
average_customer_revenue = (
    customer_summary["customer_revenue"].mean() if total_customers else 0
)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("📊 Olist Analytics Dashboard")
st.markdown(
    """
    **Business Intelligence and Sales Performance**

    An interactive analytics dashboard powered by the
    Olist Azure Lakehouse Platform, DuckDB and dbt.
    """
)
st.caption(f"Reporting period: {start_date} to {end_date}")
st.divider()


# --------------------------------------------------
# KPI CALCULATIONS
# --------------------------------------------------

total_revenue = filtered_sales["gross_revenue"].sum()
total_orders = filtered_sales["order_count"].sum()
total_items = filtered_sales["items_sold"].sum()
average_order_value = total_revenue / total_orders if total_orders else 0

delivered_orders = filtered_sales["delivered_order_count"].sum()
on_time_orders = filtered_sales["on_time_delivery_count"].sum()
on_time_rate = (
    on_time_orders / delivered_orders * 100 if delivered_orders else 0
)
average_delivery = (
    (
        filtered_sales["average_delivery_time_days"]
        * filtered_sales["delivered_order_count"]
    ).sum() / delivered_orders
    if delivered_orders else 0
)


# --------------------------------------------------
# EXECUTIVE OVERVIEW
# --------------------------------------------------

st.subheader("Executive Overview")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Revenue", f"R$ {total_revenue:,.2f}")
col2.metric("Total Orders", f"{total_orders:,.0f}")
col3.metric("Unique Customers", f"{total_customers:,.0f}")
col4.metric("Items Sold", f"{total_items:,.0f}")

col5, col6, col7 = st.columns(3)
col5.metric("Average Order Value", f"R$ {average_order_value:,.2f}")
col6.metric("On-Time Delivery", f"{on_time_rate:.1f}%")
col7.metric("Average Delivery Time", f"{average_delivery:.1f} days")

st.divider()


# --------------------------------------------------
# SALES ANALYTICS
# --------------------------------------------------

st.header("1. Sales Analytics")

sales_col1, sales_col2 = st.columns(2)

with sales_col1:
    st.subheader("Daily Revenue Trend")
    daily_revenue = filtered_sales.set_index("order_date")[["gross_revenue"]]
    st.line_chart(
        daily_revenue,
        y="gross_revenue",
        x_label="Order Date",
        y_label="Revenue (BRL)"
    )

with sales_col2:
    st.subheader("Daily Order Volume")
    daily_orders = filtered_sales.set_index("order_date")[["order_count"]]
    st.bar_chart(
        daily_orders,
        y="order_count",
        x_label="Order Date",
        y_label="Orders"
    )

st.subheader("Monthly Revenue")
monthly_sales = (
    filtered_sales
    .groupby(["year", "month"], as_index=False)
    .agg(
        revenue=("gross_revenue", "sum"),
        orders=("order_count", "sum")
    )
)
monthly_sales["period"] = (
    monthly_sales["year"].astype(str)
    + "-"
    + monthly_sales["month"].astype(str).str.zfill(2)
)
monthly_sales = monthly_sales.sort_values("period")
st.bar_chart(
    monthly_sales.set_index("period")["revenue"],
    y_label="Revenue (BRL)"
)


# --------------------------------------------------
# PRODUCT CATEGORY ANALYTICS
# --------------------------------------------------

st.divider()
st.header("2. Product Category Analytics")

cat_col1, cat_col2 = st.columns(2)

with cat_col1:
    st.subheader("Top 15 Categories by Revenue")
    top_categories = (
        categories.nlargest(15, "item_revenue").sort_values("item_revenue")
    )
    st.bar_chart(
        top_categories.set_index("product_category")["item_revenue"],
        x_label="Revenue (BRL)"
    )

with cat_col2:
    st.subheader("Items Sold by Category")
    top_items = (
        categories.nlargest(15, "items_sold").sort_values("items_sold")
    )
    st.bar_chart(
        top_items.set_index("product_category")["items_sold"],
        x_label="Items Sold"
    )

st.subheader("Category Performance Table")
st.dataframe(
    categories[
        [
            "product_category",
            "product_count",
            "items_sold",
            "order_count",
            "item_revenue",
            "average_item_price"
        ]
    ],
    use_container_width=True,
    hide_index=True
)


# --------------------------------------------------
# SELLER ANALYTICS
# --------------------------------------------------

st.divider()
st.header("3. Seller Performance Analytics")

seller_col1, seller_col2 = st.columns(2)

with seller_col1:
    st.subheader("Top 10 Sellers by Revenue")
    top_sellers = sellers.nlargest(10, "item_revenue").copy()
    top_sellers["seller_location"] = (
        top_sellers["seller_city"] + ", " + top_sellers["seller_state"]
    )
    top_sellers = top_sellers.sort_values("item_revenue")
    st.bar_chart(
        top_sellers.set_index("seller_location")["item_revenue"],
        x_label="Revenue (BRL)"
    )

with seller_col2:
    st.subheader("Revenue by Seller State")
    state_revenue = (
        sellers.groupby("seller_state", as_index=False)["item_revenue"]
        .sum()
        .sort_values("item_revenue", ascending=False)
        .head(10)
    )
    st.bar_chart(
        state_revenue.set_index("seller_state")["item_revenue"],
        x_label="Revenue (BRL)"
    )

st.subheader("Seller Performance Table")
st.dataframe(
    sellers[
        [
            "seller_id",
            "seller_city",
            "seller_state",
            "items_sold",
            "order_count",
            "distinct_products_sold",
            "item_revenue"
        ]
    ].head(50),
    use_container_width=True,
    hide_index=True
)


# --------------------------------------------------
# CUSTOMER ANALYTICS
# --------------------------------------------------

st.divider()
st.header("4. Customer Analytics")

customer_col1, customer_col2, customer_col3, customer_col4 = st.columns(4)
customer_col1.metric("Unique Customers", f"{total_customers:,.0f}")
customer_col2.metric("Repeat Customers", f"{repeat_customers:,.0f}")
customer_col3.metric("Repeat Customer Rate", f"{repeat_customer_rate:.2f}%")
customer_col4.metric(
    "Average Orders per Customer",
    f"{average_orders_per_customer:.2f}"
)

customer_col5, customer_col6 = st.columns(2)
customer_col5.metric(
    "Average Revenue per Customer",
    f"R$ {average_customer_revenue:,.2f}"
)
customer_col6.metric(
    "Customer Revenue",
    f"R$ {customer_summary['customer_revenue'].sum():,.2f}"
)

customer_chart1, customer_chart2 = st.columns(2)

with customer_chart1:
    st.subheader("Top 10 States by Customer Count")
    customer_state_counts = (
        customer_summary.groupby("customer_state")["customer_unique_id"]
        .nunique()
        .sort_values(ascending=False)
        .head(10)
        .sort_values()
    )
    st.bar_chart(customer_state_counts, x_label="Unique Customers")

with customer_chart2:
    st.subheader("Customer Purchase Frequency")
    purchase_frequency = (
        customer_summary["order_count"]
        .value_counts()
        .sort_index()
        .head(10)
    )
    purchase_frequency.index = purchase_frequency.index.map(
        lambda value: f"{value} order" if value == 1 else f"{value} orders"
    )
    st.bar_chart(purchase_frequency, x_label="Number of Customers")

st.subheader("Customer Review Performance")
review_orders = filtered_customer_orders[
    filtered_customer_orders["average_review_score"].notna()
]
if review_orders.empty:
    st.info("No customer review data is available for this date range.")
else:
    review_col1, review_col2, review_col3 = st.columns(3)
    review_col1.metric("Orders with Reviews", f"{len(review_orders):,}")
    review_col2.metric(
        "Average Review Score",
        f"{review_orders['average_review_score'].mean():.2f} / 5"
    )
    positive_reviews = int(
        review_orders["average_review_score"].between(4, 5).sum()
    )
    negative_reviews = int(
        review_orders["average_review_score"].isin([1, 2]).sum()
    )
    review_col3.metric("Positive Reviews (4–5)", f"{positive_reviews:,}")

    review_distribution = (
        review_orders["average_review_score"]
        .round()
        .value_counts()
        .reindex([1, 2, 3, 4, 5], fill_value=0)
        .sort_index()
    )
    review_distribution.index = [
        "1 star", "2 stars", "3 stars", "4 stars", "5 stars"
    ]
    st.bar_chart(review_distribution, x_label="Reviewed Orders")
    st.caption(f"Negative reviews (1–2): {negative_reviews:,}")

st.subheader("Customer Summary Table")
st.dataframe(
    customer_summary.sort_values("customer_revenue", ascending=False)[
        [
            "customer_unique_id",
            "customer_state",
            "customer_city",
            "order_count",
            "customer_revenue",
            "average_review_score"
        ]
    ].head(100),
    use_container_width=True,
    hide_index=True
)


# --------------------------------------------------
# DELIVERY ANALYTICS
# --------------------------------------------------

st.divider()
st.header("5. Delivery Performance")

delivery_col1, delivery_col2 = st.columns(2)

with delivery_col1:
    st.metric("Delivered Orders", f"{delivered_orders:,.0f}")
    st.metric("On-Time Deliveries", f"{on_time_orders:,.0f}")

with delivery_col2:
    st.metric("On-Time Delivery Rate", f"{on_time_rate:.2f}%")
    st.metric("Average Delivery Time", f"{average_delivery:.2f} days")


# --------------------------------------------------
# DATA EXPORT
# --------------------------------------------------

st.divider()
st.header("6. Data Export")

export_col1, export_col2, export_col3 = st.columns(3)

with export_col1:
    csv_sales = filtered_sales.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download Sales Data",
        data=csv_sales,
        file_name="olist_sales_analytics.csv",
        mime="text/csv"
    )

with export_col2:
    csv_categories = categories.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download Category Data",
        data=csv_categories,
        file_name="olist_category_analytics.csv",
        mime="text/csv"
    )

with export_col3:
    csv_customers = customer_summary.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download Customer Data",
        data=csv_customers,
        file_name="olist_customer_analytics.csv",
        mime="text/csv"
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()
st.caption(
    "Olist Azure Lakehouse Platform | "
    "Bronze → Silver → Gold | "
    "dbt | DuckDB | Streamlit"
)
