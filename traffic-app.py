import streamlit as st
import pandas as pd
import altair as alt
import csv

st.set_page_config(page_title="Cycling Traffic Dashboard", layout="wide")

st.title("🚴 Cycling Traffic Through the Bridge")
st.write("Upload your dataset to explore northbound, southbound, and total cycling traffic.")

# ---------------------------------------------------------
# ROBUST CSV LOADER WITH AUTOMATIC DATE CLEANING
# ---------------------------------------------------------
def load_csv(file):
    try:
        raw = file.read().decode("utf-8", errors="ignore")
        first_line = raw.split("\n")[0]

        # Detect delimiter automatically
        try:
            dialect = csv.Sniffer().sniff(first_line)
            delimiter = dialect.delimiter
        except:
            delimiter = ","  # fallback

        file.seek(0)
        df = pd.read_csv(file, delimiter=delimiter)

        # Normalize column names
        df.columns = (
            df.columns
            .str.encode("utf-8", "ignore").str.decode("utf-8")
            .str.strip()
            .str.lower()
            .str.replace(" ", "_")
            .str.replace("-", "_")
        )

        st.write("Detected columns:", df.columns.tolist())

        required = {"date_time", "south_traffic", "north_traffic", "total_traffic"}
        missing = required - set(df.columns)

        if missing:
            st.error(f"❌ Your CSV is missing required columns: {', '.join(missing)}")
            return None

        # ---------------------------------------------------------
        # AUTOMATIC DATE CLEANING (Pandas-version-safe)
        # ---------------------------------------------------------
        df["date_time"] = (
            df["date_time"]
            .astype(str)
            .str.strip()
            .str.replace("  ", " ")
        )

        # Remove AM/PM text
        df["date_time"] = (
            df["date_time"]
            .str.replace(" AM", "", regex=False)
            .str.replace(" PM", "", regex=False)
        )

        # Parse ANY US-style date (works on all Pandas versions)
        df["date_time"] = pd.to_datetime(df["date_time"], errors="coerce")

        # Drop invalid dates
        df = df.dropna(subset=["date_time"])

        # Normalized date for filtering
        df["date"] = df["date_time"].dt.normalize()

        return df

    except Exception as e:
        st.error(f"❌ Failed to load CSV: {e}")
        return None


# ---------------------------------------------------------
# FILE UPLOAD
# ---------------------------------------------------------
uploaded_file = st.file_uploader("Upload your dataset (CSV)", type=["csv"])

if uploaded_file:
    df = load_csv(uploaded_file)

    if df is not None:

        # NaT-proof datepicker
        min_date = df["date"].dropna().min()
        max_date = df["date"].dropna().max()

        st.sidebar.header("Filters")
        start_date = st.sidebar.date_input("Start date", min_date.date())
        end_date = st.sidebar.date_input("End date", max_date.date())

        # Correct mask
        mask = (
            (df["date"] >= pd.to_datetime(start_date)) &
            (df["date"] <= pd.to_datetime(end_date))
        )
        filtered = df.loc[mask]

        # ---------------------------------------------------------
        # SUMMARY METRICS
        # ---------------------------------------------------------
        st.subheader("Summary Metrics")
        col1, col2, col3 = st.columns(3)
        col1.metric("Total South Traffic", int(filtered["south_traffic"].sum()))
        col2.metric("Total North Traffic", int(filtered["north_traffic"].sum()))
        col3.metric("Total Traffic", int(filtered["total_traffic"].sum()))

        # ---------------------------------------------------------
        # TIME SERIES CHART
        # ---------------------------------------------------------
        st.subheader("Traffic Over Time")
        chart = (
            alt.Chart(filtered)
            .mark_line()
            .encode(
                x="date_time:T",
                y="total_traffic:Q",
                tooltip=["date_time", "south_traffic", "north_traffic", "total_traffic"],
            )
            .interactive()
        )
        st.altair_chart(chart, use_container_width=True)

        # ---------------------------------------------------------
        # NORTH VS SOUTH CHART
        # ---------------------------------------------------------
        st.subheader("North vs South Traffic")
        melted = filtered.melt(
            id_vars="date_time",
            value_vars=["south_traffic", "north_traffic"],
            var_name="direction",
            value_name="count",
        )

        chart2 = (
            alt.Chart(melted)
            .mark_area(opacity=0.6)
            .encode(
                x="date_time:T",
                y="count:Q",
                color="direction:N",
                tooltip=["date_time", "direction", "count"],
            )
            .interactive()
        )
        st.altair_chart(chart2, use_container_width=True)

else:
    st.info("Upload a CSV file to begin.")

