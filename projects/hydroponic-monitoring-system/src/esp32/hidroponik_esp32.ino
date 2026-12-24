/*
 * ============================================================
 *  SISTEM KONTROL NUTRISI HIDROPONIK SELADA - ESP32
 * ============================================================
 *  Layer 1 — Hardware Layer
 *  Tugas: Baca sensor, kontrol relay, kirim ke Flask API & Blynk
 * 
 *  Wiring:
 *    Sensor pH    → GPIO34 (ADC)
 *    Sensor TDS   → GPIO35 (ADC)
 *    Relay Pompa A (Nutrisi AB Mix) → GPIO26
 *    Relay Pompa B (Air)            → GPIO27
 *    Relay Pompa pH Down            → GPIO14
 *    Relay Cadangan                 → GPIO12
 * 
 *  Library yang dibutuhkan (install via Library Manager):
 *    - Blynk (by Volodymyr Shymanskyy) v1.3.x
 *    - ArduinoJson (by Benoit Blanchon) v6.x
 * ============================================================
 */

// ─── Blynk Config (isi sebelum upload) ───────────────────────
#define BLYNK_TEMPLATE_ID   "TMPL6q9D-y__u"       // ganti dengan Template ID kamu
#define BLYNK_TEMPLATE_NAME "Hidroponik Selada"
#define BLYNK_AUTH_TOKEN    "EXKe6ANrnbO745UQ8YBfFR0sF32lclpj" // ganti dengan Auth Token kamu
#define BLYNK_PRINT Serial

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <BlynkSimpleEsp32.h>

// ─── WiFi ─────────────────────────────────────────────────────
const char* WIFI_SSID     = "V2025";   // ganti
const char* WIFI_PASSWORD = "taniauhuy";   // ganti

// ─── Flask Server ─────────────────────────────────────────────
// Ganti dengan IP komputer yang menjalankan server Flask
// Pastikan ESP32 dan komputer berada di jaringan WiFi yang sama
const char* SERVER_IP   = "10.64.23.121";    // ganti dengan IP laptop/PC kamu
const int   SERVER_PORT = 5000;

// ─── Pin Definitions ──────────────────────────────────────────
#define PIN_PH_SENSOR    34   // ADC input sensor pH
#define PIN_TDS_SENSOR   35   // ADC input sensor TDS
#define PIN_RELAY_A      26   // Pompa Nutrisi AB Mix (Pompa A)
#define PIN_RELAY_B      27   // Pompa Air (Pompa B)
#define PIN_RELAY_PH_DN  14   // Pompa pH Down
#define PIN_RELAY_SPARE  12   // Relay Cadangan

// ─── Blynk Virtual Pins ───────────────────────────────────────
#define VPIN_PH          V0   // Tampil nilai pH
#define VPIN_TDS         V1   // Tampil nilai TDS
#define VPIN_STATUS      V2   // Status fuzzy (teks)
#define VPIN_RELAY_A     V3   // LED indikator Relay A
#define VPIN_RELAY_B     V4   // LED indikator Relay B
#define VPIN_RELAY_PHDN  V5   // LED indikator Relay pH Down
#define VPIN_DURATION    V6   // Durasi pompa (hasil fuzzy)
#define VPIN_FUZZY_STATUS  V7   // Label status fuzzy (teks)
#define VPIN_DURASI_DETIK  V8   // Nilai durasi crisp (angka)
#define VPIN_NOTIF         V9   // Notifikasi / alert

// ─── Kalibrasi Sensor ─────────────────────────────────────────
// pH Sensor: tegangan 0-3.3V → pH 0-14
// Sesuaikan konstanta ini dengan kalibrasi fisik sensor kamu
const float PH_OFFSET    = 0.0;    // offset kalibrasi pH
const float PH_SLOPE     = 3.5;    // slope kalibrasi (sesuaikan)

// TDS Sensor: konversi tegangan → ppm
const float VREF         = 3.3;    // tegangan referensi ESP32
const int   ADC_RES      = 4096;   // resolusi ADC 12-bit

// ─── Interval Waktu ───────────────────────────────────────────
const unsigned long SENSOR_INTERVAL  = 2000;   // baca sensor tiap 2 detik
const unsigned long SERVER_INTERVAL  = 5000;   // kirim ke server tiap 5 detik
const unsigned long CMD_POLL_INTERVAL = 3000;  // cek perintah dari server tiap 3 detik

// ─── State Variabel ───────────────────────────────────────────
float currentPH  = 0.0;
float currentTDS = 0.0;

bool relayA_active  = false;
bool relayB_active  = false;
bool relayPHdn_active = false;

unsigned long lastSensorRead = 0;
unsigned long lastServerSend = 0;
unsigned long lastCmdPoll    = 0;

// Timer aktif relay (non-blocking)
unsigned long relayA_endTime  = 0;
unsigned long relayB_endTime  = 0;
unsigned long relayPH_endTime = 0;

BlynkTimer blynkTimer;

// ─── Setup ────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);
  Serial.println("=== Sistem Hidroponik ESP32 - Starting ===");

  // Konfigurasi pin relay (active LOW - relay aktif saat LOW)
  pinMode(PIN_RELAY_A,     OUTPUT);
  pinMode(PIN_RELAY_B,     OUTPUT);
  pinMode(PIN_RELAY_PH_DN, OUTPUT);
  pinMode(PIN_RELAY_SPARE, OUTPUT);

  // Pastikan semua relay OFF saat startup
  setRelay(PIN_RELAY_A,     false);
  setRelay(PIN_RELAY_B,     false);
  setRelay(PIN_RELAY_PH_DN, false);
  setRelay(PIN_RELAY_SPARE, false);

  // Konfigurasi ADC
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db); // range 0-3.3V

  // Koneksi WiFi
  connectWiFi();

  // Koneksi Blynk
  Blynk.begin(BLYNK_AUTH_TOKEN, WIFI_SSID, WIFI_PASSWORD);

  // Timer Blynk untuk update dashboard
  blynkTimer.setInterval(2000L, updateBlynkDashboard);

  Serial.println("=== Setup selesai. Sistem berjalan. ===");
}

// ─── Loop Utama ───────────────────────────────────────────────
void loop() {
  Blynk.run();
  blynkTimer.run();

  unsigned long now = millis();

  // 1. Baca sensor secara berkala
  if (now - lastSensorRead >= SENSOR_INTERVAL) {
    lastSensorRead = now;
    readSensors();
  }

  // 2. Kirim data ke Flask server
  if (now - lastServerSend >= SERVER_INTERVAL) {
    lastServerSend = now;
    sendDataToServer();
  }

  // 3. Cek perintah dari Flask server
  if (now - lastCmdPoll >= CMD_POLL_INTERVAL) {
    lastCmdPoll = now;
    pollCommandFromServer();
  }

  // 4. Matikan relay jika durasi sudah habis (non-blocking)
  checkRelayTimers();
}

// ─── Baca Sensor ──────────────────────────────────────────────
void readSensors() {
  currentPH  = readPH();
  currentTDS = readTDS();

  Serial.printf("[SENSOR] pH: %.2f | TDS: %.1f ppm\n", currentPH, currentTDS);
}

float readPH() {
  // Baca rata-rata 10 sampel untuk meredam noise
  int sum = 0;
  for (int i = 0; i < 10; i++) {
    sum += analogRead(PIN_PH_SENSOR);
    delay(10);
  }
  float avgADC = sum / 10.0;
  float voltage = avgADC * VREF / ADC_RES;
  // Rumus konversi (sesuaikan dengan kalibrasi sensor kamu)
  float ph = 7.0 + (2.5 - voltage) * PH_SLOPE + PH_OFFSET;
  return constrain(ph, 0.0, 14.0);
}

float readTDS() {
  int sum = 0;
  for (int i = 0; i < 10; i++) {
    sum += analogRead(PIN_TDS_SENSOR);
    delay(10);
  }
  float avgADC = sum / 10.0;
  float voltage = avgADC * VREF / ADC_RES;
  // Konversi tegangan → TDS (ppm) — rumus umum sensor TDS analog
  float tds = (133.42 * voltage * voltage * voltage
             - 255.86 * voltage * voltage
             + 857.39 * voltage) * 0.5;
  return constrain(tds, 0.0, 3000.0);
}

// ─── Kirim Data ke Flask Server ───────────────────────────────
void sendDataToServer() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[SERVER] WiFi terputus, melewati pengiriman.");
    return;
  }

  HTTPClient http;
  String url = "http://" + String(SERVER_IP) + ":" + SERVER_PORT + "/api/sensor";
  http.begin(url);
  http.addHeader("Content-Type", "application/json");

  // Buat JSON payload
  StaticJsonDocument<200> doc;
  doc["ph"]  = round(currentPH  * 100) / 100.0;
  doc["tds"] = round(currentTDS * 10)  / 10.0;
  doc["relay_a"]    = relayA_active;
  doc["relay_b"]    = relayB_active;
  doc["relay_phdn"] = relayPHdn_active;

  String payload;
  serializeJson(doc, payload);

  int httpCode = http.POST(payload);

  if (httpCode == 200) {
    Serial.printf("[SERVER] Data terkirim → pH:%.2f TDS:%.1f\n", currentPH, currentTDS);
  } else {
    Serial.printf("[SERVER] Gagal kirim, HTTP code: %d\n", httpCode);
  }

  http.end();
}

// ─── Poll Perintah dari Flask Server ──────────────────────────
void pollCommandFromServer() {
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  String url = "http://" + String(SERVER_IP) + ":" + SERVER_PORT + "/api/command";
  http.begin(url);

  int httpCode = http.GET();

  if (httpCode == 200) {
    String response = http.getString();
    StaticJsonDocument<300> doc;
    DeserializationError err = deserializeJson(doc, response);

    if (!err) {
      // Ambil durasi sebelum activateRelay
      int dur_a    = doc["relay_a"]["duration_ms"]    | 0;
      int dur_phdn = doc["relay_phdn"]["duration_ms"] | 0;

      // Eksekusi perintah relay
      if (doc.containsKey("relay_a") && doc["relay_a"]["active"]) {
        activateRelay(PIN_RELAY_A, dur_a > 0 ? dur_a : 5000, "A");
      }
      if (doc.containsKey("relay_b") && doc["relay_b"]["active"]) {
        int duration = doc["relay_b"]["duration_ms"] | 3000;
        activateRelay(PIN_RELAY_B, duration, "B");
      }
      if (doc.containsKey("relay_phdn") && doc["relay_phdn"]["active"]) {
        activateRelay(PIN_RELAY_PH_DN, dur_phdn > 0 ? dur_phdn : 4000, "pH Down");
      }

      // Update durasi ke Blynk
      updateBlynkAfterCommand(dur_a, dur_phdn);
    }
  }

  http.end();
}


// ─── Kontrol Relay ────────────────────────────────────────────
void setRelay(int pin, bool state) {
  // Relay Module aktif LOW (LOW = ON, HIGH = OFF)
  digitalWrite(pin, state ? LOW : HIGH);
}

void activateRelay(int pin, int durationMs, const char* name) {
  setRelay(pin, true);
  Serial.printf("[RELAY] Pompa %s AKTIF selama %d ms\n", name, durationMs);

  if (pin == PIN_RELAY_A) {
    relayA_active = true;
    relayA_endTime = millis() + durationMs;
  } else if (pin == PIN_RELAY_B) {
    relayB_active = true;
    relayB_endTime = millis() + durationMs;
  } else if (pin == PIN_RELAY_PH_DN) {
    relayPHdn_active = true;
    relayPH_endTime = millis() + durationMs;
  }
}

void checkRelayTimers() {
  unsigned long now = millis();

  if (relayA_active && now >= relayA_endTime) {
    setRelay(PIN_RELAY_A, false);
    relayA_active = false;
    Serial.println("[RELAY] Pompa A MATI (durasi habis)");
  }
  if (relayB_active && now >= relayB_endTime) {
    setRelay(PIN_RELAY_B, false);
    relayB_active = false;
    Serial.println("[RELAY] Pompa B MATI (durasi habis)");
  }
  if (relayPHdn_active && now >= relayPH_endTime) {
    setRelay(PIN_RELAY_PH_DN, false);
    relayPHdn_active = false;
    Serial.println("[RELAY] Pompa pH Down MATI (durasi habis)");
  }
}

// ─── Update Dashboard Blynk ───────────────────────────────────
void updateBlynkDashboard() {
  // Nilai sensor
  Blynk.virtualWrite(VPIN_PH,    currentPH);
  Blynk.virtualWrite(VPIN_TDS,   currentTDS);

  // Status relay (LED widget)
  Blynk.virtualWrite(VPIN_RELAY_A,    relayA_active    ? 1 : 0);
  Blynk.virtualWrite(VPIN_RELAY_B,    relayB_active    ? 1 : 0);
  Blynk.virtualWrite(VPIN_RELAY_PHDN, relayPHdn_active ? 1 : 0);

  // Kirim label kondisi pH ke Blynk (Label widget)
  String labelPH = "";
  if      (currentPH < 5.5)  labelPH = "ASAM ⚠️";
  else if (currentPH <= 6.8) labelPH = "NORMAL ✅";
  else                        labelPH = "BASA ⚠️";
  Blynk.virtualWrite(VPIN_FUZZY_STATUS, labelPH);

  // Kirim notifikasi ke Blynk jika kondisi tidak normal
  static String lastNotif = "";
  String notif = "";
  if (currentPH < 5.5 || currentPH > 6.8) {
    notif = "⚠️ pH Abnormal: " + String(currentPH, 2);
  } else if (currentTDS < 600) {
    notif = "⚠️ TDS Rendah: " + String((int)currentTDS) + " ppm";
  } else if (currentTDS > 1200) {
    notif = "⚠️ TDS Terlalu Tinggi: " + String((int)currentTDS) + " ppm";
  } else {
    notif = "✅ Sistem Normal";
  }

  // Hanya kirim notif jika status berubah (hemat kuota Blynk)
  if (notif != lastNotif) {
    Blynk.virtualWrite(VPIN_NOTIF, notif);
    lastNotif = notif;
  }
}

// Dipanggil setelah pollCommandFromServer() berhasil dapat perintah
void updateBlynkAfterCommand(int durasi_a_ms, int durasi_phdn_ms) {
  float durasi_total = (durasi_a_ms + durasi_phdn_ms) / 1000.0;
  Blynk.virtualWrite(VPIN_DURASI_DETIK, durasi_total);
}

// ─── Blynk: Terima perintah manual dari Blynk ─────────────────
// (Optional: bisa diaktifkan lewat tombol di dashboard Blynk)
BLYNK_WRITE(V10) {
  // Tombol manual Pompa A di Blynk
  int val = param.asInt();
  if (val == 1) activateRelay(PIN_RELAY_A, 5000, "A (Manual)");
}

BLYNK_WRITE(V11) {
  // Tombol manual Pompa pH Down di Blynk
  int val = param.asInt();
  if (val == 1) activateRelay(PIN_RELAY_PH_DN, 4000, "pH Down (Manual)");
}

// ─── WiFi Helper ──────────────────────────────────────────────
void connectWiFi() {
  Serial.printf("[WiFi] Menghubungkan ke %s", WIFI_SSID);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n[WiFi] Terhubung!");
    Serial.printf("[WiFi] IP ESP32: %s\n", WiFi.localIP().toString().c_str());
  } else {
    Serial.println("\n[WiFi] GAGAL terhubung. Cek SSID/Password.");
  }
}
