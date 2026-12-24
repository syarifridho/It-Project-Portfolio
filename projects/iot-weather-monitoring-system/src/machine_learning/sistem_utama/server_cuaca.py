import time
import json
import sqlite3
import requests
import datetime
import joblib
import pandas as pd
import os

from collections import deque

# =====================================================
# KONFIGURASI
# =====================================================

TS_CHANNEL_ID = ""
TS_READ_API = ""

TELEGRAM_TOKEN = ""
TELEGRAM_CHAT_ID = ""

# =====================================================
# PATH
# =====================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE = os.path.join(
    BASE_DIR,
    "..",
    "web_dashboard",
    "database.db"
)

MODEL_PATH = os.path.join(
    BASE_DIR,
    "rf_cuaca_30menit.pkl"
)

ENCODER_PATH = os.path.join(
    BASE_DIR,
    "label_encoder_30menit.pkl"
)

# =====================================================
# CEK FILE
# =====================================================

print("Memuat Model Random Forest...")

if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(
        f"Model tidak ditemukan:\n{MODEL_PATH}"
    )

if not os.path.exists(ENCODER_PATH):
    raise FileNotFoundError(
        f"Label encoder tidak ditemukan:\n{ENCODER_PATH}"
    )

model = joblib.load(MODEL_PATH)
label_encoder = joblib.load(ENCODER_PATH)

print("Model berhasil dimuat")
print("Database :", DATABASE)

# =====================================================
# HISTORY
# =====================================================

history = deque(maxlen=16)

# =====================================================
# DATABASE
# =====================================================

def simpan_database(data, prediksi):

    try:

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO sensor_data
        (
            waktu,
            suhu,
            kelembapan,
            tekanan,
            cahaya,
            hujan,
            prediksi
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            data["Suhu"],
            data["Kelembapan"],
            data["Tekanan_Udara"],
            data["Intensitas_Cahaya"],
            data["Curah_Hujan"],
            prediksi
        ))

        conn.commit()
        conn.close()

    except Exception as e:

        print("Database Error :", e)


def simpan_proses_prediksi(
    data,
    fitur,
    history_data,
    hasil
):

    try:

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        cursor.execute("""
INSERT INTO proses_prediksi
(
    waktu,
    suhu,
    kelembapan,
    tekanan,
    cahaya,
    hujan,
    hasil_prediksi,
    fitur_json,
    history_json
)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
""",
(
    datetime.datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    ),

    data["Suhu"],
    data["Kelembapan"],
    data["Tekanan_Udara"],
    data["Intensitas_Cahaya"],
    data["Curah_Hujan"],

    hasil,

    json.dumps(fitur),

    json.dumps(history_data)
))

        conn.commit()
        conn.close()

    except Exception as e:

        print("Database Error :", e)

# =====================================================
# TELEGRAM
# =====================================================

def kirim_telegram(pesan):

    try:

        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
            data={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": pesan
            },
            timeout=10
        )

        print("Telegram terkirim")

    except Exception as e:

        print("Telegram gagal :", e)

# =====================================================
# HISTORY AWAL
# =====================================================

last_entry_id = None

def load_history_awal():

    global last_entry_id

    url = (
        f"https://api.thingspeak.com/channels/"
        f"{TS_CHANNEL_ID}/feeds.json"
        f"?api_key={TS_READ_API}&results=16"
    )

    response = requests.get(url, timeout=10)

    feeds = response.json()["feeds"]

    history.clear()

    for feed in feeds:

        history.append({
            "Suhu": float(feed["field1"] or 0),
            "Kelembapan": float(feed["field2"] or 0),
            "Tekanan_Udara": float(feed["field3"] or 0),
            "Intensitas_Cahaya": float(feed["field4"] or 0),
            "Curah_Hujan": float(feed["field5"] or 0)
        })

    if len(feeds) > 0:
        last_entry_id = feeds[-1]["entry_id"]

    print(
        f"Histori awal berhasil dimuat "
        f"({len(history)} data)"
    )

# =====================================================
# DATA TERBARU
# =====================================================

def ambil_data_terbaru():

    global last_entry_id

    url = (
        f"https://api.thingspeak.com/channels/"
        f"{TS_CHANNEL_ID}/feeds.json"
        f"?api_key={TS_READ_API}&results=1"
    )

    try:

        response = requests.get(
            url,
            timeout=10
        )

        feed = response.json()["feeds"][0]

        entry_id = feed["entry_id"]

        if entry_id == last_entry_id:
            return None

        last_entry_id = entry_id

        return {
            "Suhu": float(feed["field1"] or 0),
            "Kelembapan": float(feed["field2"] or 0),
            "Tekanan_Udara": float(feed["field3"] or 0),
            "Intensitas_Cahaya": float(feed["field4"] or 0),
            "Curah_Hujan": float(feed["field5"] or 0)
        }

    except Exception as e:

        print("Gagal ambil data :", e)
        return None

# =====================================================
# FITUR RF
# =====================================================

def buat_fitur(df):

    latest = df.iloc[-1]
    lag5 = df.iloc[-6]
    lag15 = df.iloc[0]

    fitur = {}

    fitur["Suhu"] = float(latest["Suhu"])
    fitur["Kelembapan"] = float(latest["Kelembapan"])
    fitur["Tekanan_Udara"] = float(latest["Tekanan_Udara"])
    fitur["Intensitas_Cahaya"] = float(latest["Intensitas_Cahaya"])
    fitur["Curah_Hujan"] = float(latest["Curah_Hujan"])

    fitur["hour"] = int(datetime.datetime.now().hour)
    fitur["minute"] = int(datetime.datetime.now().minute)

    for kolom in [
        "Suhu",
        "Kelembapan",
        "Tekanan_Udara",
        "Intensitas_Cahaya"
    ]:

        fitur[f"{kolom}_lag_5"] = float(lag5[kolom])
        fitur[f"{kolom}_delta_5"] = float(latest[kolom] - lag5[kolom])

        fitur[f"{kolom}_lag_15"] = float(lag15[kolom])
        fitur[f"{kolom}_delta_15"] = float(latest[kolom] - lag15[kolom])

    fitur["Suhu_roll_mean_15"] = float(df["Suhu"].mean())
    fitur["Kelembapan_roll_mean_15"] = float(df["Kelembapan"].mean())
    fitur["Tekanan_Udara_roll_mean_15"] = float(df["Tekanan_Udara"].mean())
    fitur["Intensitas_Cahaya_roll_mean_15"] = float(df["Intensitas_Cahaya"].mean())

    return fitur

# =====================================================
# MAIN
# =====================================================

load_history_awal()

feature_order = list(model.feature_names_in_)

status_terakhir = None

print("Server Prediksi Cuaca 30 Menit Aktif")

while True:

    try:

        data = ambil_data_terbaru()

        if data is not None:

            history.append(data)

            print(
                datetime.datetime.now(),
                data
            )

            if len(history) == 16:

                df_hist = pd.DataFrame(history)

                fitur = buat_fitur(df_hist)

                X = pd.DataFrame(
                    [[fitur[col] for col in feature_order]],
                    columns=feature_order
                )

                pred = model.predict(X)[0]

                hasil = label_encoder.inverse_transform(
                    [pred]
                )[0]

                print(
                    f"Prediksi 30 menit ke depan: {hasil}"
                )

                simpan_database(
                    data,
                    hasil
                )

                simpan_proses_prediksi(
                    data,
                    fitur,
                    list(history),
                    hasil
                )

                if hasil != status_terakhir:

                    kirim_telegram(
                        f"🌦️ Prediksi Cuaca 30 Menit: {hasil}"
                    )

                    status_terakhir = hasil

        time.sleep(120)

    except Exception as e:

        print("ERROR :", e)
        time.sleep(30)