from pathlib import Path

import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import numpy as np


st.set_page_config(page_title="Sales Explorer Dashboard", layout="wide")

# Load Data
DATA_PATH = Path(__file__).with_name("cleaned_orders.csv")

if not DATA_PATH.exists():
    st.error(f"Data file not found: {DATA_PATH}")
    st.stop()

df = pd.read_csv(DATA_PATH)

# Convert date column
df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

# Extract month
df["month"] = df["order_date"].dt.strftime("%B")

# Resolve the category/sub-category columns used in the dataset
category_col = next((col for col in ["category", "category_x", "category_y"] if col in df.columns), None)
sub_category_col = next((col for col in ["sub_category", "sub_category_x", "sub_category_y"] if col in df.columns), None)

if category_col is None or sub_category_col is None:
    st.error("The expected category columns were not found in the dataset.")
    st.stop()

# Standardize column names for downstream logic
df["category"] = df[category_col]
df["sub_category"] = df[sub_category_col]

st.title("📊 Category & Sub-Category Sales Explorer")

# =====================
# SIDEBAR FILTERS
# =====================

st.sidebar.header("Filters")

category_options = sorted(df["category"].dropna().astype(str).unique())
category_filter = st.sidebar.multiselect(
    "Select Category",
    options=category_options,
    default=category_options,
)

month_filter = st.sidebar.selectbox(
    "Select Month",
    options=["All"] + sorted(df["month"].dropna().unique().tolist()),
)

filtered_df = df[df["category"].astype(str).isin(category_filter)]

if month_filter != "All":
    filtered_df = filtered_df[filtered_df["month"] == month_filter]

# =====================
# KPI CARDS
# =====================

total_sales = float(filtered_df["sales"].sum())
total_orders = int(filtered_df["order_id"].nunique())
avg_order_value = total_sales / total_orders if total_orders else 0.0

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Sales", f"${total_sales:,.2f}")

with col2:
    st.metric("Total Orders", total_orders)

with col3:
    st.metric("Average Order Value", f"${avg_order_value:,.2f}")

# =====================
# NUMPY ALERT
# =====================

sales_values = filtered_df["sales"].dropna()
if sales_values.empty:
    threshold = 0.0
else:
    threshold = float(np.percentile(sales_values, 90))

high_orders = filtered_df[filtered_df["sales"] > threshold]
st.info(f"High Value Orders (>90th Percentile): {len(high_orders)}")

# =====================
# SALES BY CATEGORY
# =====================

st.subheader("Sales by Category")

category_sales = filtered_df.groupby("category")["sales"].sum()

fig, ax = plt.subplots()
category_sales.plot(kind="bar", ax=ax)
ax.set_ylabel("Sales")
ax.set_title("Sales by Category")

st.pyplot(fig)

# =====================
# TOP 10 SUB-CATEGORIES
# =====================

st.subheader("Top 10 Sub-Categories by Sales")

subcat_sales = (
    filtered_df.groupby("sub_category")["sales"]
    .sum()
    .sort_values(ascending=False)
    .head(10)
)

fig, ax = plt.subplots()
subcat_sales.plot(kind="barh", ax=ax)
ax.set_xlabel("Sales")
ax.set_title("Top 10 Sub-Categories by Sales")

st.pyplot(fig)

# =====================
# MONTHLY SALES TREND
# =====================

st.subheader("Monthly Sales Trend")

monthly_sales = filtered_df.groupby(filtered_df["order_date"].dt.to_period("M"))["sales"].sum()

fig, ax = plt.subplots()
monthly_sales.plot(kind="line", marker="o", ax=ax)
ax.set_ylabel("Sales")
ax.set_title("Monthly Sales Trend")

st.pyplot(fig)

# =====================
# TABLE
# =====================

st.subheader("Sub-Category Sales & Profit")

table_data = (
    filtered_df.groupby("sub_category")
    .agg(Sales=("sales", "sum"), Profit=("profit", "sum"))
    .sort_values(by="Sales", ascending=False)
)

st.dataframe(table_data)