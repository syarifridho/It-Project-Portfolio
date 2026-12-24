#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BME280.h>
#include <BH1750.h>
#include <WiFi.h>
#include <HTTPClient.h>

// --- KONFIGURASI WIFI & THINGSPEAK  ---
const char* ssid = "realmeZz"; 
const char* password = "aserehe20";
const char* serverName = "http://api.thingspeak.com/update";
String apiKey = "DKU5CPU5KCDK610N"; 

// --- KONFIGURASI SENSOR CURAH HUJAN ---
const int pin_interrupt = 14; 
const float milimeter_per_tip = 0.40; 
volatile long int jumlah_tip = 0;
volatile unsigned long last_tip_time = 0; 
float curah_hujan = 0.00;

// --- INISIALISASI SENSOR I2C ---
Adafruit_BME280 bme;
BH1750 lightMeter;

// --- TIMER INTERVAL 2 MENIT ---
unsigned long previousMillis = 0;
const long interval = 120000; // 120.000 milidetik = 2 menit

// --- FUNGSI INTERRUPT ESP32 ---
void IRAM_ATTR hitung_curah_hujan() {
  unsigned long current_time = millis();
  if (current_time - last_tip_time > 500) { 
    jumlah_tip++;
    last_tip_time = current_time;
  }
}

void setup() {
  Serial.begin(115200);
  Serial.println("\nSistem Prediksi Cuaca Memulai...");

  // 1. Inisialisasi Sensor
  Wire.begin(21, 22);
  if (!bme.begin(0x76, &Wire)) {
    Serial.println("Error: Sensor BME280 tidak terdeteksi!");
    while (1);
  }
  if (!lightMeter.begin(BH1750::CONTINUOUS_HIGH_RES_MODE)) {
    Serial.println("Error: Sensor Cahaya BH1750 tidak terdeteksi!");
    while (1);
  }
  pinMode(pin_interrupt, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(pin_interrupt), hitung_curah_hujan, FALLING);

  // 2. Koneksi ke Jaringan Wi-Fi
  Serial.print("Menghubungkan ke WiFi: ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);
  
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi Terhubung Sukses!");
  Serial.print("Alamat IP ESP32: ");
  Serial.println(WiFi.localIP());
  
  Serial.println("Semua Sistem Siap. Menunggu interval 2 menit pertama...");
}

void loop() {
  unsigned long currentMillis = millis();

  // Mengeksekusi blok ini setiap 2 menit
  if (currentMillis - previousMillis >= interval) {
    previousMillis = currentMillis;

    // 1. Membaca Seluruh Sensor
    float temperature = bme.readTemperature();
    float humidity = bme.readHumidity();
    float pressure = bme.readPressure() / 100.0F; 
    float lux = lightMeter.readLightLevel();
    curah_hujan = jumlah_tip * milimeter_per_tip;

    // Menampilkan Hasil ke Serial Monitor
    Serial.println("\n=== DATA SENSOR (Interval 2 Menit) ===");
    Serial.print("Suhu: "); Serial.print(temperature, 2); Serial.print(" C | ");
    Serial.print("Kelembapan: "); Serial.print(humidity, 2); Serial.print(" % | ");
    Serial.print("Tekanan: "); Serial.print(pressure, 2); Serial.println(" hPa");
    Serial.print("Cahaya: "); Serial.print(lux, 2); Serial.print(" Lux | ");
    Serial.print("Hujan: "); Serial.print(curah_hujan, 2); Serial.println(" mm");

// 2. Transmisi Data ke ThingSpeak via HTTP GET
    if(WiFi.status() == WL_CONNECTED){
      HTTPClient http;
      
      // Merangkai URL (Endpoint + API Key + Data 5 Field)
      String serverPath = String(serverName) + "?api_key=" + apiKey + 
                          "&field1=" + String(temperature) +
                          "&field2=" + String(humidity) +
                          "&field3=" + String(pressure) +
                          "&field4=" + String(lux) +
                          "&field5=" + String(curah_hujan);
      
      // Memulai koneksi dan mengirim permintaan
      http.begin(serverPath.c_str());
      int httpResponseCode = http.GET();
      
      if (httpResponseCode > 0) {
        Serial.print("-> Berhasil dikirim ke ThingSpeak! (HTTP Response: ");
        Serial.print(httpResponseCode);
        Serial.println(")");
      } else {
        Serial.print("-> Gagal mengirim data. Error code: ");
        Serial.println(httpResponseCode);
      }
      // Menutup koneksi untuk menghemat memori
      http.end(); 
    } else {
      Serial.println("-> Peringatan: Koneksi WiFi terputus!");
    }
    Serial.println("======================================");

    // 3. Mereset jumlah tip hujan untuk siklus 2 menit berikutnya
    jumlah_tip = 0; 
  }
}