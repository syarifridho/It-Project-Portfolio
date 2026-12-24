/**************************************************
 * MONITORING SUHU RUANGAN ESP32 + BLYNK
 **************************************************/

#define BLYNK_TEMPLATE_ID ""
#define BLYNK_TEMPLATE_NAME ""
#define BLYNK_AUTH_TOKEN ""

#define BLYNK_PRINT Serial

#include <WiFi.h>
#include <BlynkSimpleEsp32.h>
#include <DHT.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

/* ===== WIFI ===== */
char ssid[] = "realmeZz";
char pass[] = "aserehe20";

/* ===== PIN ===== */
#define DHTPIN 18
#define DHTTYPE DHT22
#define PIR_PIN 13
#define FAN_PIN 26
#define BUZZER_PIN 14
#define LED_GREEN 25
#define LED_RED 27

/* ===== AMBANG BATAS SUHU ===== */
#define TEMP_THRESHOLD 32.0   // 32 derajat Celsius

/* ===== OBJEK ===== */
DHT dht(DHTPIN, DHTTYPE);
LiquidCrystal_I2C lcd(0x27, 16, 2);
BlynkTimer timer;

/* ===== VARIABEL ===== */
bool fanManual = false;
bool statusPanas = false;
bool statusPanasPrev = false;

/* ===== KONTROL FAN MANUAL DARI BLYNK ===== */
BLYNK_WRITE(V3) {
  fanManual = param.asInt();
  digitalWrite(FAN_PIN, fanManual);
}

/* ===== FUNGSI PEMBACAAN SENSOR ===== */
void readSensors() {
  float suhu = dht.readTemperature();
  float hum  = dht.readHumidity();
  int pir    = digitalRead(PIR_PIN);

  if (isnan(suhu) || isnan(hum)) {
    Serial.println("Gagal membaca DHT22");
    return;
  }

  /* Kirim data ke Blynk */
  Blynk.virtualWrite(V0, suhu);
  Blynk.virtualWrite(V1, hum);
  Blynk.virtualWrite(V2, pir);

  /* Tentukan status suhu */
  statusPanas = (suhu >= TEMP_THRESHOLD);

  /* Kirim notifikasi hanya saat status berubah */
  if (statusPanas != statusPanasPrev) {

    if (statusPanas) {
      Blynk.logEvent("suhu_panas", "⚠️ Peringatan! Suhu Ruangan Panas");
    }

    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("Suhu: ");
    lcd.print(suhu);
    lcd.print(" C");

    lcd.setCursor(0, 1);
    lcd.print(statusPanas ? "Status: PANAS" : "Status: AMAN");

    statusPanasPrev = statusPanas;
  }

  /* ===== OUTPUT ===== */
  digitalWrite(LED_RED, statusPanas);      // MERAH = PANAS
  digitalWrite(LED_GREEN, !statusPanas);   // HIJAU = AMAN
  digitalWrite(BUZZER_PIN, statusPanas);

  if (!fanManual) {
    digitalWrite(FAN_PIN, statusPanas);
  }

  /* ===== DEBUG ===== */
  Serial.print("Suhu: ");
  Serial.print(suhu);
  Serial.print(" C | Hum: ");
  Serial.print(hum);
  Serial.print(" % | PIR: ");
  Serial.println(pir);
}

/* ===== SETUP ===== */
void setup() {
  Serial.begin(115200);

  pinMode(PIR_PIN, INPUT_PULLDOWN);
  pinMode(FAN_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_RED, OUTPUT);

  dht.begin();

  Wire.begin(21, 22);   // SDA, SCL ESP32
  lcd.init();
  lcd.backlight();

  Blynk.begin(BLYNK_AUTH_TOKEN, ssid, pass);

  timer.setInterval(3000L, readSensors);
}

/* ===== LOOP ===== */
void loop() {
  Blynk.run();
  timer.run();
}
