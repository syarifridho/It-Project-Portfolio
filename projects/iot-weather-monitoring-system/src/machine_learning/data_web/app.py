from flask import Flask, render_template, jsonify
import sqlite3
import json
import os
import joblib

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE = os.path.join(
    BASE_DIR,
    "database.db"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(
    BASE_DIR,
    "..",
    "sistem_utama",
    "rf_cuaca_30menit.pkl"
)

if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(
        f"Model tidak ditemukan:\n{MODEL_PATH}\n"
        f"Pastikan struktur folder sesuai: "
        f"web_dashboard/ dan sistem_utama/ harus sejajar."
    )

model = joblib.load(MODEL_PATH)


def row_to_dict(row):
    """Konversi sqlite3.Row menjadi dict biasa agar bisa di-jsonify."""
    if row is None:
        return None
    return dict(row)


# =====================================================
# DASHBOARD UTAMA
# =====================================================

def get_latest_data():

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM sensor_data
        ORDER BY id DESC
        LIMIT 1
    """)

    latest = cursor.fetchone()

    cursor.execute("""
        SELECT *
        FROM sensor_data
        ORDER BY id DESC
        LIMIT 20
    """)

    history = cursor.fetchall()

    conn.close()

    return latest, history

def get_chart_data():

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM sensor_data
        ORDER BY id DESC
        LIMIT 50
    """)

    rows = cursor.fetchall()

    conn.close()

    rows = list(rows)[::-1]

    labels = []
    suhu = []
    kelembapan = []
    tekanan = []
    cahaya = []
    hujan = []

    for row in rows:

        labels.append(row["waktu"])

        suhu.append(row["suhu"])
        kelembapan.append(row["kelembapan"])
        tekanan.append(row["tekanan"])
        cahaya.append(row["cahaya"])
        hujan.append(row["hujan"])

    return {
        "labels": labels,
        "suhu": suhu,
        "kelembapan": kelembapan,
        "tekanan": tekanan,
        "cahaya": cahaya,
        "hujan": hujan
    }

def get_latest_proses():

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM proses_prediksi
        ORDER BY id DESC
        LIMIT 1
    """)

    proses = cursor.fetchone()

    conn.close()

    return proses

def get_feature_importance():

    nama_fitur = list(
        model.feature_names_in_
    )

    nilai_importance = list(
        model.feature_importances_
    )

    data = []

    for nama, nilai in zip(
        nama_fitur,
        nilai_importance
    ):

        data.append({
            "fitur": nama,
            "nilai": round(float(nilai), 4)
        })

    data = sorted(
        data,
        key=lambda x: x["nilai"],
        reverse=True
    )

    return data


@app.route("/")
def dashboard():

    latest, history = get_latest_data()

    chart_data = get_chart_data()

    return render_template(
        "index.html",
        latest=latest,
        history=history,
        chart_data=chart_data
    )


@app.route("/api/data")
def api_data():
    """
    Endpoint JSON untuk auto-update dashboard utama
    tanpa reload halaman (dipanggil via fetch() di index.html).
    """

    latest, history = get_latest_data()

    chart_data = get_chart_data()

    return jsonify({
        "latest": row_to_dict(latest),
        "history": [row_to_dict(r) for r in history],
        "chart_data": chart_data
    })


# =====================================================
# HALAMAN PROSES RANDOM FOREST
# =====================================================

def get_proses_data():
    """
    Mengambil 30 riwayat proses prediksi terakhir beserta
    27 fitur masing-masing, dan data sensor prediksi terbaru.
    Dipakai bersama oleh route HTML (/proses) dan JSON (/api/proses).
    """

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM proses_prediksi
        ORDER BY id DESC
        LIMIT 30
    """)

    rows = cursor.fetchall()

    hasil = []

    for row in rows:

        fitur = json.loads(
            row["fitur_json"]
        )

        hasil.append({
            "id": row["id"],
            "waktu": row["waktu"],
            "suhu": row["suhu"],
            "kelembapan": row["kelembapan"],
            "tekanan": row["tekanan"],
            "cahaya": row["cahaya"],
            "hujan": row["hujan"],
            "prediksi": row["hasil_prediksi"],
            "fitur": fitur
        })

    conn.close()

    data_terbaru = hasil[0] if hasil else None

    return hasil, data_terbaru


@app.route("/proses")
def proses():

    hasil, data_terbaru = get_proses_data()

    importance = get_feature_importance()

    return render_template(
        "proses.html",
        data=hasil,
        data_terbaru=data_terbaru,
        importance=importance
    )


@app.route("/api/proses")
def api_proses():
    """
    Endpoint JSON untuk auto-update halaman proses Random Forest
    tanpa reload halaman (dipanggil via fetch() di proses.html).
    Feature importance tidak disertakan karena nilainya tetap
    (atribut model, bukan data sensor) sehingga tidak perlu di-poll ulang.
    """

    hasil, data_terbaru = get_proses_data()

    return jsonify({
        "data": hasil,
        "data_terbaru": data_terbaru
    })


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )