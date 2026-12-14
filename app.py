import os

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Food Delivery Dashboard", page_icon="🍽️", layout="wide")

DEFAULT_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "food_delivery_file_clean.csv")
# Restaurant background (swap this URL or upload your own image from the sidebar)
BG_URL = "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1920&q=80"


# ---------- Background / styling ----------
def set_background(url: str):
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image:
                linear-gradient(rgba(15,10,8,0.82), rgba(15,10,8,0.88)),
                url("{url}");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
            background-color: #1a110d;  /* fallback if image fails to load */
        }}
        [data-testid="stHeader"] {{ background: transparent; }}
        [data-testid="stSidebar"] {{
            background: rgba(30,18,12,0.88);
            backdrop-filter: blur(6px);
        }}
        h1, h2, h3, h4, p, label, span, div[data-testid="stMarkdownContainer"] {{ color: #fbeedd; }}
        [data-testid="stMetric"] {{
            background: rgba(255,255,255,0.08);
            border: 1px solid rgba(255,190,110,0.35);
            border-radius: 14px;
            padding: 14px 18px;
        }}
        [data-testid="stMetricValue"] {{ color: #ffb347; }}
        .block-container {{ padding-top: 2rem; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------- Data ----------
@st.cache_data
def load_data(src) -> pd.DataFrame:
    # Raw data exactly as in the file: no cleaning, no removal, no renaming
    return pd.read_csv(src)


set_background(BG_URL)

st.sidebar.title("🍽️ Filters")
upload = st.sidebar.file_uploader("Upload CSV (optional)", type="csv")
bg_upload = st.sidebar.file_uploader("Custom background image (optional)", type=["jpg", "jpeg", "png"])
if bg_upload is not None:
    import base64

    b64 = base64.b64encode(bg_upload.getvalue()).decode()
    set_background(f"data:image/{bg_upload.type.split('/')[-1]};base64,{b64}")

if upload is not None:
    df = load_data(upload)
elif os.path.exists(DEFAULT_CSV):
    df = load_data(DEFAULT_CSV)
else:
    st.error("Put food_delivery_file_clean.csv next to app.py or upload it from the sidebar.")
    st.stop()

cities = st.sidebar.multiselect("City", sorted(df["City"].unique()), default=sorted(df["City"].unique()))
slots = st.sidebar.multiselect("Time slot", sorted(df["Time_Slot"].unique()), default=sorted(df["Time_Slot"].unique()))
statuses = st.sidebar.multiselect("Status", sorted(df["Status"].unique()), default=sorted(df["Status"].unique()))

f = df[df["City"].isin(cities) & df["Time_Slot"].isin(slots) & df["Status"].isin(statuses)]

# ---------- Header & KPIs ----------
st.title("🍽️ Food Delivery Performance Dashboard")
st.caption("Karachi · Lahore · Islamabad — orders, delivery times and revenue")

if f.empty:
    st.warning("No data for the selected filters.")
    st.stop()

delivered = f[f["Status"] == "Delivered"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Orders", f"{len(f):,}")
c2.metric("Revenue (Delivered)", f"Rs {delivered['Order_Amount'].sum():,.0f}")
c3.metric("Avg delivery time", f"{delivered['Delivery_Min'].mean():.1f} min")
c4.metric("Cancellation rate", f"{(f['Status'] == 'Cancelled').mean() * 100:.1f}%")

# ---------- Charts ----------
def style(fig):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#fbeedd",
        legend_title_text="",
        margin=dict(l=10, r=10, t=50, b=10),
    )
    return fig


COLORS = ["#ffb347", "#e4572e", "#6bb36b", "#4ea5d9"]
left, right = st.columns(2)

with left:
    d = delivered.groupby("City", as_index=False)["Delivery_Min"].mean()
    st.plotly_chart(
        style(px.bar(d, x="City", y="Delivery_Min", color="City", color_discrete_sequence=COLORS,
                     title="Average delivery time by city (min)")),
    )

with right:
    d = delivered.groupby("Time_Slot", as_index=False)["Order_Amount"].sum()
    st.plotly_chart(
        style(px.pie(d, names="Time_Slot", values="Order_Amount", hole=0.45,
                     color_discrete_sequence=COLORS, title="Revenue share by time slot")),
    )

left, right = st.columns(2)
with left:
    d = f.groupby(["City", "Status"], as_index=False).size()
    st.plotly_chart(
        style(px.bar(d, x="City", y="size", color="Status", barmode="stack",
                     color_discrete_sequence=COLORS, title="Orders by city and status")),
    )
with right:
    st.plotly_chart(
        style(px.scatter(delivered, x="Delivery_Min", y="Order_Amount", color="City",
                         color_discrete_sequence=COLORS, title="Order amount vs delivery time")),
    )

# ---------- Table ----------
with st.expander("Show data"):
    st.dataframe(f)
    st.download_button("Download CSV", f.to_csv(index=False), "orders.csv", "text/csv")
