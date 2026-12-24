"""
================================================================
  SISTEM KONTROL NUTRISI HIDROPONIK SELADA
  Layer 2 — Sistem Cerdas (Flask + Fuzzy Logic Mamdani + SQLite)
================================================================
  Jalankan dengan:  python app.py
  Buka browser ke: http://localhost:5000

  Instalasi dependensi:
    pip install flask flask-cors numpy scikit-fuzzy networkx
  
  SQLite sudah built-in Python, tidak perlu install tambahan.
================================================================
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl
from datetime import datetime
from collections import deque
import threading
import sqlite3
import os

app = Flask(__name__)
CORS(app)

# ─── Konfigurasi Database SQLite ─────────────────────────────
DB_PATH = "hidroponik.db"   # file database disimpan di folder yang sama dengan app.py

# ─── Penyimpanan In-Memory (untuk kecepatan real-time) ───────
MAX_HISTORY = 100
sensor_history = deque(maxlen=MAX_HISTORY)

latest_sensor = {
    "ph": 6.5, "tds": 700.0,
    "relay_a": False, "relay_b": False, "relay_phdn": False,
    "timestamp": datetime.now().isoformat()
}

pending_command = {
    "relay_a":    {"active": False, "duration_ms": 0},
    "relay_b":    {"active": False, "duration_ms": 0},
    "relay_phdn": {"active": False, "duration_ms": 0},
}

latest_fuzzy_result = {
    "status_ph": "Normal", "status_tds": "Normal",
    "keputusan": "Kondisi Normal",
    "durasi_pompa_a_ms": 0, "durasi_pompa_phdn_ms": 0,
    "crispvalue": 0.0, "timestamp": datetime.now().isoformat()
}

data_lock = threading.Lock()


# ═══════════════════════════════════════════════════════════════
#  DATABASE SQLite
# ═══════════════════════════════════════════════════════════════

def get_db():
    """Buka koneksi database SQLite (thread-safe)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row   # hasil query bisa diakses seperti dict
    return conn


def init_db():
    """
    Inisialisasi database — buat tabel jika belum ada.
    Dipanggil sekali saat server pertama kali start.
    """
    conn = get_db()
    cursor = conn.cursor()

    # Tabel utama: log semua pembacaan sensor
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_log (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp     TEXT    NOT NULL,
            ph            REAL    NOT NULL,
            tds           REAL    NOT NULL,
            status_ph     TEXT    NOT NULL,
            status_tds    TEXT    NOT NULL,
            keputusan     TEXT    NOT NULL,
            crispvalue    REAL    NOT NULL,
            durasi_a_ms   INTEGER NOT NULL DEFAULT 0,
            durasi_phdn_ms INTEGER NOT NULL DEFAULT 0,
            relay_a       INTEGER NOT NULL DEFAULT 0,
            relay_b       INTEGER NOT NULL DEFAULT 0,
            relay_phdn    INTEGER NOT NULL DEFAULT 0
        )
    """)

    # Tabel event: log setiap kali pompa diaktifkan
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pump_event (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp  TEXT    NOT NULL,
            pump_name  TEXT    NOT NULL,
            duration_ms INTEGER NOT NULL,
            trigger    TEXT    NOT NULL
        )
    """)

    conn.commit()
    conn.close()
    print(f"[DB] Database SQLite siap: {os.path.abspath(DB_PATH)}")


def db_insert_sensor(ph, tds, fuzzy_result, relay_a, relay_b, relay_phdn):
    """Simpan satu baris data sensor + hasil fuzzy ke database."""
    try:
        conn = get_db()
        conn.execute("""
            INSERT INTO sensor_log
              (timestamp, ph, tds, status_ph, status_tds, keputusan,
               crispvalue, durasi_a_ms, durasi_phdn_ms,
               relay_a, relay_b, relay_phdn)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            datetime.now().isoformat(),
            round(ph, 2),
            round(tds, 1),
            fuzzy_result["status_ph"],
            fuzzy_result["status_tds"],
            fuzzy_result["keputusan"],
            fuzzy_result["crispvalue"],
            fuzzy_result["durasi_pompa_a_ms"],
            fuzzy_result["durasi_pompa_phdn_ms"],
            1 if relay_a else 0,
            1 if relay_b else 0,
            1 if relay_phdn else 0
        ))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[DB ERROR] insert sensor: {e}")


def db_insert_pump_event(pump_name, duration_ms, trigger):
    """Catat event pompa aktif ke tabel pump_event."""
    try:
        conn = get_db()
        conn.execute("""
            INSERT INTO pump_event (timestamp, pump_name, duration_ms, trigger)
            VALUES (?,?,?,?)
        """, (datetime.now().isoformat(), pump_name, duration_ms, trigger))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[DB ERROR] insert pump event: {e}")


def db_get_history(limit=50):
    """Ambil N data terakhir dari database untuk ditampilkan di tabel."""
    try:
        conn = get_db()
        rows = conn.execute("""
            SELECT * FROM sensor_log
            ORDER BY id DESC LIMIT ?
        """, (limit,)).fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except Exception as e:
        print(f"[DB ERROR] get history: {e}")
        return []


def db_get_stats():
    """Ambil statistik ringkasan dari database."""
    try:
        conn = get_db()
        stats = conn.execute("""
            SELECT
                COUNT(*)         AS total_records,
                ROUND(AVG(ph),2) AS avg_ph,
                ROUND(MIN(ph),2) AS min_ph,
                ROUND(MAX(ph),2) AS max_ph,
                ROUND(AVG(tds),1) AS avg_tds,
                ROUND(MIN(tds),1) AS min_tds,
                ROUND(MAX(tds),1) AS max_tds,
                SUM(relay_a)     AS total_pompa_a,
                SUM(relay_phdn)  AS total_pompa_phdn
            FROM sensor_log
        """).fetchone()
        pump_events = conn.execute(
            "SELECT COUNT(*) AS total FROM pump_event"
        ).fetchone()
        conn.close()
        result = dict(stats)
        result["total_pump_events"] = pump_events["total"]
        return result
    except Exception as e:
        print(f"[DB ERROR] get stats: {e}")
        return {}


def db_get_chart_data(limit=100):
    """Ambil data untuk grafik (urutan dari lama ke baru)."""
    try:
        conn = get_db()
        rows = conn.execute("""
            SELECT timestamp, ph, tds FROM sensor_log
            ORDER BY id DESC LIMIT ?
        """, (limit,)).fetchall()
        conn.close()
        # Balik urutan agar chart tampil dari kiri (lama) ke kanan (baru)
        return [dict(r) for r in reversed(rows)]
    except Exception as e:
        print(f"[DB ERROR] get chart data: {e}")
        return []


# ═══════════════════════════════════════════════════════════════
#  FUZZY LOGIC MAMDANI
# ═══════════════════════════════════════════════════════════════

def build_fuzzy_system():
    ph_var  = ctrl.Antecedent(np.arange(0, 14.1, 0.1), 'ph')
    tds_var = ctrl.Antecedent(np.arange(0, 2001, 1),   'tds')
    durasi_var = ctrl.Consequent(np.arange(0, 31, 1),  'durasi_pompa')

    ph_var['asam']   = fuzz.trimf(ph_var.universe,  [0,   0,   6.5])
    ph_var['normal'] = fuzz.trimf(ph_var.universe,  [5.5, 6.0, 6.8])
    ph_var['basa']   = fuzz.trimf(ph_var.universe,  [6.5, 14,  14])

    tds_var['rendah'] = fuzz.trimf(tds_var.universe, [0,    0,    800])
    tds_var['normal'] = fuzz.trimf(tds_var.universe, [600,  900,  1200])
    tds_var['tinggi'] = fuzz.trimf(tds_var.universe, [1000, 2000, 2000])

    durasi_var['singkat'] = fuzz.trimf(durasi_var.universe, [0,  0,  10])
    durasi_var['sedang']  = fuzz.trimf(durasi_var.universe, [5,  15, 20])
    durasi_var['lama']    = fuzz.trimf(durasi_var.universe, [15, 30, 30])

    rules = [
        ctrl.Rule(ph_var['asam']   & tds_var['rendah'], durasi_var['lama']),
        ctrl.Rule(ph_var['normal'] & tds_var['rendah'], durasi_var['sedang']),
        ctrl.Rule(ph_var['normal'] & tds_var['normal'], durasi_var['singkat']),
        ctrl.Rule(ph_var['basa']   & tds_var['rendah'], durasi_var['lama']),
        ctrl.Rule(ph_var['asam']   & tds_var['normal'], durasi_var['sedang']),
        ctrl.Rule(ph_var['basa']   & tds_var['normal'], durasi_var['sedang']),
        ctrl.Rule(tds_var['tinggi'], durasi_var['singkat']),
    ]

    system = ctrl.ControlSystem(rules)
    return ctrl.ControlSystemSimulation(system)


def classify_ph(ph_value):
    if ph_value < 5.5:   return "Asam"
    elif ph_value <= 6.8: return "Normal"
    else:                 return "Basa"


def classify_tds(tds_value):
    if tds_value < 600:    return "Rendah"
    elif tds_value <= 1200: return "Normal"
    else:                   return "Tinggi"


def run_fuzzy(ph, tds):
    try:
        sim = build_fuzzy_system()
        sim.input['ph']  = float(ph)
        sim.input['tds'] = float(tds)
        sim.compute()

        durasi_detik = sim.output['durasi_pompa']
        durasi_ms    = int(durasi_detik * 1000)
        status_ph    = classify_ph(ph)
        status_tds   = classify_tds(tds)

        if status_ph == "Normal" and status_tds == "Normal":
            keputusan        = "Kondisi Normal - Tidak perlu pompa"
            aktif_pompa_a    = False
            aktif_pompa_phdn = False
            durasi_a_ms      = 0
            durasi_phdn_ms   = 0
        elif status_ph == "Asam":
            keputusan        = f"pH Asam ({ph:.2f}) - Aktifkan Pompa pH Down"
            aktif_pompa_a    = status_tds == "Rendah"
            aktif_pompa_phdn = True
            durasi_a_ms      = durasi_ms if aktif_pompa_a else 0
            durasi_phdn_ms   = durasi_ms
        elif status_ph == "Basa":
            keputusan        = f"pH Basa ({ph:.2f}) - Aktifkan Pompa Nutrisi"
            aktif_pompa_a    = True
            aktif_pompa_phdn = False
            durasi_a_ms      = durasi_ms
            durasi_phdn_ms   = 0
        elif status_tds == "Rendah":
            keputusan        = f"TDS Rendah ({tds:.0f} ppm) - Aktifkan Pompa Nutrisi"
            aktif_pompa_a    = True
            aktif_pompa_phdn = False
            durasi_a_ms      = durasi_ms
            durasi_phdn_ms   = 0
        elif status_tds == "Tinggi":
            keputusan        = f"TDS Tinggi ({tds:.0f} ppm) - Aktifkan Pompa Air"
            aktif_pompa_a    = False
            aktif_pompa_phdn = False
            durasi_a_ms      = 0
            durasi_phdn_ms   = 0
        else:
            keputusan        = "Kondisi Perlu Penyesuaian"
            aktif_pompa_a    = True
            aktif_pompa_phdn = False
            durasi_a_ms      = durasi_ms
            durasi_phdn_ms   = 0

        return {
            "status_ph":            status_ph,
            "status_tds":           status_tds,
            "keputusan":            keputusan,
            "durasi_pompa_a_ms":    durasi_a_ms,
            "durasi_pompa_phdn_ms": durasi_phdn_ms,
            "crispvalue":           round(durasi_detik, 2),
            "aktif_pompa_a":        aktif_pompa_a,
            "aktif_pompa_phdn":     aktif_pompa_phdn,
            "timestamp":            datetime.now().isoformat()
        }

    except Exception as e:
        print(f"[FUZZY ERROR] {e}")
        return {
            "status_ph": "Error", "status_tds": "Error",
            "keputusan": f"Error fuzzy: {str(e)}",
            "durasi_pompa_a_ms": 0, "durasi_pompa_phdn_ms": 0,
            "crispvalue": 0.0, "aktif_pompa_a": False,
            "aktif_pompa_phdn": False, "timestamp": datetime.now().isoformat()
        }


# ═══════════════════════════════════════════════════════════════
#  REST API ENDPOINTS
# ═══════════════════════════════════════════════════════════════

@app.route('/api/sensor', methods=['POST'])
def receive_sensor():
    """Terima data sensor dari ESP32, proses fuzzy, simpan ke DB."""
    global latest_sensor, latest_fuzzy_result, pending_command

    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON data"}), 400

    ph  = float(data.get('ph',  6.5))
    tds = float(data.get('tds', 700.0))
    relay_a   = bool(data.get('relay_a',    False))
    relay_b   = bool(data.get('relay_b',    False))
    relay_phdn = bool(data.get('relay_phdn', False))
    now = datetime.now().isoformat()

    with data_lock:
        latest_sensor = {
            "ph": round(ph, 2), "tds": round(tds, 1),
            "relay_a": relay_a, "relay_b": relay_b,
            "relay_phdn": relay_phdn, "timestamp": now
        }

        fuzzy_result = run_fuzzy(ph, tds)
        latest_fuzzy_result = fuzzy_result

        # Simpan ke in-memory history
        sensor_history.append({
            "ph": round(ph, 2), "tds": round(tds, 1),
            "status_ph":  fuzzy_result["status_ph"],
            "status_tds": fuzzy_result["status_tds"],
            "keputusan":  fuzzy_result["keputusan"],
            "durasi_ms":  fuzzy_result["durasi_pompa_a_ms"],
            "timestamp":  now
        })

        # ── Simpan ke SQLite ──
        db_insert_sensor(ph, tds, fuzzy_result, relay_a, relay_b, relay_phdn)

        # ── Catat event pompa jika ada yang aktif ──
        if fuzzy_result["aktif_pompa_a"] and fuzzy_result["durasi_pompa_a_ms"] > 0:
            db_insert_pump_event(
                "Pompa A (Nutrisi)",
                fuzzy_result["durasi_pompa_a_ms"],
                fuzzy_result["keputusan"]
            )
        if fuzzy_result["aktif_pompa_phdn"] and fuzzy_result["durasi_pompa_phdn_ms"] > 0:
            db_insert_pump_event(
                "Pompa pH Down",
                fuzzy_result["durasi_pompa_phdn_ms"],
                fuzzy_result["keputusan"]
            )

        pending_command = {
            "relay_a":    {"active": fuzzy_result["aktif_pompa_a"],    "duration_ms": fuzzy_result["durasi_pompa_a_ms"]},
            "relay_b":    {"active": False,                             "duration_ms": 0},
            "relay_phdn": {"active": fuzzy_result["aktif_pompa_phdn"], "duration_ms": fuzzy_result["durasi_pompa_phdn_ms"]}
        }

    print(f"[API] pH:{ph:.2f} TDS:{tds:.1f} → {fuzzy_result['keputusan']}")
    return jsonify({"status": "ok", "fuzzy": fuzzy_result, "command": pending_command}), 200


@app.route('/api/command', methods=['GET'])
def get_command():
    """ESP32 polling perintah dari server."""
    global pending_command
    with data_lock:
        cmd = pending_command.copy()
        pending_command = {
            "relay_a":    {"active": False, "duration_ms": 0},
            "relay_b":    {"active": False, "duration_ms": 0},
            "relay_phdn": {"active": False, "duration_ms": 0},
        }
    return jsonify(cmd), 200


@app.route('/api/status', methods=['GET'])
def get_status():
    """Status lengkap sistem untuk dashboard."""
    with data_lock:
        return jsonify({
            "sensor":        latest_sensor,
            "fuzzy":         latest_fuzzy_result,
            "history_count": len(sensor_history)
        }), 200


@app.route('/api/history', methods=['GET'])
def get_history():
    """Riwayat dari SQLite (default 50 terakhir, bisa pakai ?limit=N)."""
    limit = request.args.get('limit', 50, type=int)
    rows  = db_get_history(limit)
    return jsonify(rows), 200


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Statistik ringkasan dari seluruh data di database."""
    return jsonify(db_get_stats()), 200


@app.route('/api/chart', methods=['GET'])
def get_chart_data():
    """Data untuk grafik, urut dari lama ke baru."""
    limit = request.args.get('limit', 100, type=int)
    return jsonify(db_get_chart_data(limit)), 200


@app.route('/api/db/export', methods=['GET'])
def export_db():
    """Export seluruh sensor_log sebagai JSON (untuk keperluan laporan/skripsi)."""
    rows = db_get_history(limit=10000)
    return jsonify(rows), 200


@app.route('/api/fuzzy/test', methods=['POST'])
def test_fuzzy():
    """Test fuzzy logic dengan nilai manual."""
    data = request.get_json()
    ph   = float(data.get('ph',  6.0))
    tds  = float(data.get('tds', 700))
    return jsonify(run_fuzzy(ph, tds)), 200


@app.route('/')
def dashboard():
    return render_template('dashboard.html')


# ═══════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════

if __name__ == '__main__':
    init_db()   # ← Inisialisasi database saat pertama kali start
    print("=" * 60)
    print("  SISTEM HIDROPONIK - Flask + SQLite Server")
    print("=" * 60)
    print(f"  Dashboard  : http://localhost:5000")
    print(f"  Database   : {os.path.abspath(DB_PATH)}")
    print(f"  API Sensor : POST /api/sensor")
    print(f"  API Stats  : GET  /api/stats")
    print(f"  API Export : GET  /api/db/export")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=True)