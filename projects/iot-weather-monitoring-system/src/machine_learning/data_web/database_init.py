import sqlite3
import os

# =====================================================
# LOKASI DATABASE
# =====================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE = os.path.join(
    BASE_DIR,
    "database.db"
)

# =====================================================
# KONEKSI DATABASE
# =====================================================

conn = sqlite3.connect(DATABASE)

cursor = conn.cursor()

# =====================================================
# TABEL SENSOR DATA
# =====================================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS sensor_data (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    waktu TEXT,

    suhu REAL,
    kelembapan REAL,
    tekanan REAL,
    cahaya REAL,
    hujan REAL,

    prediksi TEXT
)
""")

# =====================================================
# TABEL PROSES PREDIKSI RANDOM FOREST
# =====================================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS proses_prediksi (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    waktu TEXT,

    suhu REAL,
    kelembapan REAL,
    tekanan REAL,
    cahaya REAL,
    hujan REAL,

    hasil_prediksi TEXT,

    fitur_json TEXT,

    history_json TEXT
)
""")

# =====================================================
# SIMPAN
# =====================================================

conn.commit()
conn.close()

print("Database berhasil dibuat")