"""
================================================================
  SIMULATOR ESP32 — Testing Server Tanpa Hardware
================================================================
  Jalankan script ini untuk mensimulasikan ESP32 mengirim data
  ke Flask server, sehingga dashboard bisa diuji tanpa alat.

  Cara pakai:
    1. Jalankan server dulu:  python app.py
    2. Baru jalankan ini:     python simulator_esp32.py
================================================================
"""

import requests
import time
import random
import math

SERVER_URL = "http://localhost:5000"

def simulate_ph(t):
    """Simulasikan nilai pH yang berubah pelan (gelombang sinus + noise)."""
    base = 6.2
    wave = 0.6 * math.sin(t / 30.0)
    noise = random.uniform(-0.05, 0.05)
    ph = base + wave + noise
    return round(max(4.5, min(8.5, ph)), 2)

def simulate_tds(t):
    """Simulasikan nilai TDS yang menurun lalu diisi ulang."""
    base = 850
    wave = -150 * math.sin(t / 45.0)
    noise = random.uniform(-20, 20)
    tds = base + wave + noise
    return round(max(200, min(1800, tds)), 1)

def send_sensor_data(ph, tds, relay_a=False, relay_b=False, relay_phdn=False):
    payload = {
        "ph":         ph,
        "tds":        tds,
        "relay_a":    relay_a,
        "relay_b":    relay_b,
        "relay_phdn": relay_phdn
    }
    try:
        res = requests.post(f"{SERVER_URL}/api/sensor", json=payload, timeout=3)
        if res.status_code == 200:
            data = res.json()
            fuzzy = data.get("fuzzy", {})
            print(f"  [SENT]   pH:{ph:.2f} | TDS:{tds:.1f} ppm")
            print(f"  [FUZZY]  {fuzzy.get('keputusan','—')} | Crisp: {fuzzy.get('crispvalue',0):.1f}s")
        else:
            print(f"  [ERROR]  HTTP {res.status_code}")
    except Exception as e:
        print(f"  [ERROR]  Tidak bisa konek ke server: {e}")
        print("           Pastikan Flask server sudah berjalan (python app.py)")

def check_command():
    try:
        res = requests.get(f"{SERVER_URL}/api/command", timeout=3)
        if res.status_code == 200:
            cmd = res.json()
            if cmd["relay_a"]["active"]:
                print(f"  [CMD]    → Pompa A AKTIF {cmd['relay_a']['duration_ms']}ms")
            if cmd["relay_phdn"]["active"]:
                print(f"  [CMD]    → Pompa pH Down AKTIF {cmd['relay_phdn']['duration_ms']}ms")
    except:
        pass

print("=" * 55)
print("  SIMULATOR ESP32 — Hidroponik Selada")
print("=" * 55)
print(f"  Target server: {SERVER_URL}")
print("  Tekan Ctrl+C untuk berhenti\n")

t = 0
try:
    while True:
        print(f"\n[Loop #{t+1}] ─────────────────────────────────")
        ph  = simulate_ph(t)
        tds = simulate_tds(t)
        send_sensor_data(ph, tds)
        check_command()
        t += 1
        time.sleep(2)
except KeyboardInterrupt:
    print("\n\n  Simulator dihentikan.")
