import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px

from streamlit_autorefresh import st_autorefresh

# =====================================
# AUTO REFRESH
# =====================================

st_autorefresh(
    interval=5000,
    key="refresh"
)

# =====================================
# PAGE CONFIG
# =====================================

st.set_page_config(
    page_title="Monitoring Tangis Bayi",
    layout="wide"
)

# =====================================
# LOAD DATABASE
# =====================================

DB_PATH = "data/baby_monitor.db"

conn = sqlite3.connect(DB_PATH)

query = """
SELECT *
FROM monitoring
ORDER BY id DESC
LIMIT 500
"""

df = pd.read_sql_query(
    query,
    conn
)

conn.close()

# =====================================
# HEADER
# =====================================

st.title("👶 Monitoring Tangis Bayi")
st.markdown("---")

# =====================================
# DATABASE KOSONG
# =====================================

if df.empty:

    st.warning(
        "Belum ada data monitoring yang tersimpan."
    )

    st.stop()

# =====================================
# URUTKAN BERDASARKAN WAKTU
# =====================================

df["timestamp"] = pd.to_datetime(
    df["timestamp"]
)

df = df.sort_values(
    by="timestamp"
)

# =====================================
# DATA TERBARU
# =====================================

latest = df.iloc[-1]

# =====================================
# STATISTIK RINGKAS
# =====================================

total_data = len(df)

total_tenang = len(
    df[df["status"] == "TENANG"]
)

persentase_tenang = round(
    (total_tenang / total_data) * 100,
    1
)

col1, col2, col3, col4 = st.columns(4)

with col1:

    st.metric(
        "Amplitude",
        latest["amplitude"]
    )

with col2:

    st.metric(
        "Motion",
        latest["motion"]
    )

with col3:

    st.metric(
        "Status",
        latest["status"]
    )

with col4:

    st.metric(
        "Tenang (%)",
        f"{persentase_tenang}%"
    )

st.markdown("---")

# =====================================
# GRAFIK AMPLITUDE
# =====================================

st.subheader(
    "📈 Grafik Intensitas Suara"
)

fig_amp = px.line(
    df,
    x="timestamp",
    y="amplitude",
    markers=True,
    title="Amplitude Sensor Suara"
)

st.plotly_chart(
    fig_amp,
    use_container_width=True
)

# =====================================
# GRAFIK MOTION
# =====================================

st.subheader(
    "🏃 Grafik Aktivitas Gerakan"
)

fig_motion = px.line(
    df,
    x="timestamp",
    y="motion",
    markers=True,
    title="Aktivitas Sensor PIR"
)

st.plotly_chart(
    fig_motion,
    use_container_width=True
)

# =====================================
# DISTRIBUSI STATUS
# =====================================

st.subheader(
    "🥧 Distribusi Status Bayi"
)

status_count = (
    df["status"]
    .value_counts()
    .reset_index()
)

status_count.columns = [
    "status",
    "jumlah"
]

fig_pie = px.pie(
    status_count,
    names="status",
    values="jumlah",
    hole=0.4
)

st.plotly_chart(
    fig_pie,
    use_container_width=True
)

# =====================================
# STATISTIK STATUS
# =====================================

st.subheader(
    "📊 Statistik Status"
)

status_table = (
    df["status"]
    .value_counts()
    .reset_index()
)

status_table.columns = [
    "Status",
    "Jumlah"
]

st.dataframe(
    status_table,
    use_container_width=True
)

# =====================================
# RIWAYAT MONITORING
# =====================================

st.subheader(
    "📋 Riwayat Monitoring"
)

st.dataframe(
    df.sort_values(
        by="timestamp",
        ascending=False
    ),
    use_container_width=True,
    height=500
)