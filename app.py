import streamlit as st
import pandas as pd

st.set_page_config(page_title="Reconciliation Dashboard", layout="wide")

st.title("💳 Payment Reconciliation Dashboard")
st.markdown("Upload your datasets or use sample data to detect mismatches.")

# -------------------------------
# Upload Section
# -------------------------------
st.sidebar.header("📂 Upload CSV Files")

platform_file = st.sidebar.file_uploader("Upload Platform CSV", type=["csv"])
bank_file = st.sidebar.file_uploader("Upload Bank CSV", type=["csv"])

use_sample = st.sidebar.checkbox("Use Sample Data", value=True)

# -------------------------------
# Sample Data Function
# -------------------------------
def generate_sample_data():
    platform = pd.DataFrame([
        {"txn_id": "T1", "date": "2025-03-28", "amount": 100.00},
        {"txn_id": "T2", "date": "2025-03-29", "amount": 200.00},
        {"txn_id": "T3", "date": "2025-03-30", "amount": 150.50},
        {"txn_id": "T4", "date": "2025-03-31", "amount": 300.25},
        {"txn_id": "T5", "date": "2025-03-31", "amount": 50.75},
        {"txn_id": "T6", "date": "2025-03-31", "amount": -100.00},
    ])

    bank = pd.DataFrame([
        {"txn_id": "T1", "settlement_date": "2025-03-29", "amount": 100.00},
        {"txn_id": "T2", "settlement_date": "2025-03-31", "amount": 200.00},
        {"txn_id": "T3", "settlement_date": "2025-04-01", "amount": 150.50},
        {"txn_id": "T4", "settlement_date": "2025-03-31", "amount": 300.20},
        {"txn_id": "T4", "settlement_date": "2025-03-31", "amount": 300.20},
        {"txn_id": "T7", "settlement_date": "2025-03-31", "amount": -100.00},
    ])

    return platform, bank

# -------------------------------
# Load Data
# -------------------------------
if use_sample:
    platform, bank = generate_sample_data()
else:
    if platform_file and bank_file:
        platform = pd.read_csv(platform_file)
        bank = pd.read_csv(bank_file)
    else:
        st.warning("Please upload both CSV files or use sample data.")
        st.stop()

# Convert date columns safely
if "date" in platform.columns:
    platform["date"] = pd.to_datetime(platform["date"], errors="coerce")

if "settlement_date" in bank.columns:
    bank["settlement_date"] = pd.to_datetime(bank["settlement_date"], errors="coerce")

# -------------------------------
# Show Data
# -------------------------------
col1, col2 = st.columns(2)

with col1:
    st.subheader("📄 Platform Transactions")
    st.dataframe(platform)

with col2:
    st.subheader("🏦 Bank Settlements")
    st.dataframe(bank)

# -------------------------------
# Reconciliation Logic
# -------------------------------
missing_in_bank = platform[~platform['txn_id'].isin(bank['txn_id'])]
missing_in_platform = bank[~bank['txn_id'].isin(platform['txn_id'])]
duplicates = bank[bank.duplicated('txn_id', keep=False)]

merged = pd.merge(platform, bank, on='txn_id', how='inner', suffixes=('_p','_b'))

amount_mismatch = merged[merged['amount_p'] != merged['amount_b']]

timing_diff = merged[
    (merged['date'].notna()) &
    (merged['settlement_date'].notna()) &
    (merged['date'].dt.month != merged['settlement_date'].dt.month)
]

# Totals
platform_total = platform['amount'].sum()
bank_total = bank['amount'].sum()
difference = bank_total - platform_total

# -------------------------------
# Report Section
# -------------------------------
st.markdown("---")
st.header("📊 Reconciliation Report")

def show_section(title, df):
    st.subheader(title)
    if df.empty:
        st.success("No issues found")
    else:
        st.dataframe(df)

show_section("❌ Missing in Bank", missing_in_bank)
show_section("❌ Missing in Platform", missing_in_platform)
show_section("⚠️ Duplicate Transactions", duplicates)
show_section("💰 Amount Mismatch", amount_mismatch)
show_section("⏱ Timing Differences", timing_diff)


st.markdown("---")
st.subheader("📥 Download Reports")

# Combine all issues into one dataframe
def tag_df(df, issue_name):
    if df.empty:
        return pd.DataFrame()
    df_copy = df.copy()
    df_copy["issue_type"] = issue_name
    return df_copy

combined_report = pd.concat([
    tag_df(missing_in_bank, "Missing in Bank"),
    tag_df(missing_in_platform, "Missing in Platform"),
    tag_df(duplicates, "Duplicate"),
    tag_df(amount_mismatch, "Amount Mismatch"),
    tag_df(timing_diff, "Timing Difference")
])

if not combined_report.empty:
    csv = combined_report.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="⬇️ Download Reconciliation Report",
        data=csv,
        file_name="reconciliation_report.csv",
        mime="text/csv"
    )
else:
    st.info("No discrepancies to download")

# -------------------------------
# Summary
# -------------------------------
st.markdown("---")
st.header("📈 Summary")

col1, col2, col3 = st.columns(3)

col1.metric("Platform Total", f"₹{platform_total}")
col2.metric("Bank Total", f"₹{bank_total}")
col3.metric("Difference", f"₹{difference}")



st.markdown("---")
st.header("📊 Issue Summary Chart")

summary_data = {
    "Issue Type": [
        "Missing in Bank",
        "Missing in Platform",
        "Duplicates",
        "Amount Mismatch",
        "Timing Difference"
    ],
    "Count": [
        len(missing_in_bank),
        len(missing_in_platform),
        len(duplicates),
        len(amount_mismatch),
        len(timing_diff)
    ]
}

summary_df = pd.DataFrame(summary_data)

st.bar_chart(summary_df.set_index("Issue Type"))