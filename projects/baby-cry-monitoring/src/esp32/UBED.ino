// ======================================================
// BLYNK CONFIGURATION
// ======================================================

#define BLYNK_TEMPLATE_ID "TMPL6GnX5W8e-"
#define BLYNK_TEMPLATE_NAME "Monitoring Tangis Bayi"
#define BLYNK_AUTH_TOKEN "unszopc08_kyQAxKxgSNxGjte5jvBJEE"

#define BLYNK_PRINT Serial

// ======================================================
// LIBRARY
// ======================================================

#include <WiFi.h>
#include <WiFiClient.h>
#include <HTTPClient.h>
#include <BlynkSimpleEsp32.h>
#include <driver/i2s.h>

// ======================================================
// WIFI
// ======================================================

char ssid[] = "EMRIS";
char pass[] = "21062003";

// ======================================================
// FLASK SERVER
// ======================================================

// GANTI DENGAN IP KOMPUTER YANG MENJALANKAN server.py

const char* serverName =
"http://192.168.1.5:5000/sensor";

// ======================================================
// PIN CONFIGURATION
// ======================================================

#define I2S_WS   15
#define I2S_SD   32
#define I2S_SCK  14

#define I2S_PORT I2S_NUM_0

#define PIR_PIN 13

// ======================================================
// GLOBAL VARIABLE
// ======================================================

BlynkTimer timer;

unsigned long lastMotionReset = 0;
unsigned long lastNotification = 0;

int motionCounter = 0;

bool lastPirState = LOW;

// ======================================================
// FUNCTION DECLARATION
// ======================================================

void prosesSistem();
void kirimKeServer(int amplitude, int motion);
void updateMotionCounter();

// ======================================================
// I2S SETUP
// ======================================================

void setupI2S()
{
  const i2s_config_t i2s_config =
  {
    .mode =
      (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX),

    .sample_rate = 16000,

    .bits_per_sample =
      I2S_BITS_PER_SAMPLE_32BIT,

    .channel_format =
      I2S_CHANNEL_FMT_ONLY_LEFT,

    .communication_format =
      I2S_COMM_FORMAT_STAND_I2S,

    .intr_alloc_flags = 0,

    .dma_buf_count = 8,

    .dma_buf_len = 1024,

    .use_apll = false
  };

  i2s_driver_install(
    I2S_PORT,
    &i2s_config,
    0,
    NULL
  );

  const i2s_pin_config_t pin_config =
  {
    .bck_io_num = I2S_SCK,

    .ws_io_num = I2S_WS,

    .data_out_num = -1,

    .data_in_num = I2S_SD
  };

  i2s_set_pin(
    I2S_PORT,
    &pin_config
  );

  i2s_start(I2S_PORT);
}

// ======================================================
// READ MICROPHONE
// ======================================================

int32_t getAmplitude()
{
  int32_t sample = 0;

  size_t bytesIn = 0;

  int32_t max_val = -2147483648;
  int32_t min_val = 2147483647;

  for (int i = 0; i < 256; i++)
  {
    esp_err_t result =
      i2s_read(
        I2S_PORT,
        &sample,
        sizeof(sample),
        &bytesIn,
        pdMS_TO_TICKS(100)
      );

    if (result == ESP_OK)
    {
      sample >>= 14;

      if (sample > max_val)
        max_val = sample;

      if (sample < min_val)
        min_val = sample;
    }
  }

  return (max_val - min_val);
}

// ======================================================
// PIR MOTION COUNTER
// ======================================================

void updateMotionCounter()
{
  bool currentPir =
    digitalRead(PIR_PIN);

  if (currentPir == HIGH &&
      lastPirState == LOW)
  {
    motionCounter++;

    Serial.print(
      "Motion Detected : "
    );

    Serial.println(
      motionCounter
    );
  }

  lastPirState =
    currentPir;
}

// ======================================================
// SEND DATA TO PYTHON SERVER
// ======================================================

void kirimKeServer(
  int amplitude,
  int motion
)
{
  if (WiFi.status() == WL_CONNECTED)
  {
    HTTPClient http;

    http.begin(serverName);

    http.addHeader(
      "Content-Type",
      "application/json"
    );

    String jsonData =
      "{\"amplitude\":" +
      String(amplitude) +
      ",\"motion\":" +
      String(motion) +
      "}";

    int httpCode =
      http.POST(jsonData);

    Serial.print(
      "HTTP Code : "
    );

    Serial.println(
      httpCode
    );

    http.end();
  }
  else
  {
    Serial.println(
      "WiFi Disconnected"
    );
  }
}

// ======================================================
// MAIN PROCESS
// ======================================================

void prosesSistem()
{
  int32_t amplitude =
    getAmplitude();

  // Noise filter

  if (amplitude < 1500)
  {
    amplitude = 0;
  }

  // Motion score

  int motionScore =
    constrain(
      motionCounter * 10,
      0,
      100
    );

  String statusBayi =
    "AMAN";

  bool suaraKeras =
    (amplitude > 8000);

  bool gerakanAktif =
    (motionScore > 30);

  // ==========================
  // STATUS LOGIC
  // ==========================

  if (suaraKeras &&
      gerakanAktif)
  {
    statusBayi =
      "BAYI MENANGIS & AKTIF";

    // Anti spam notifikasi

    if (
      millis() -
      lastNotification >
      30000
    )
    {
      Blynk.logEvent(
        "notifikasi_tangis",
        "Bayi menangis dan aktif bergerak!"
      );

      lastNotification =
        millis();
    }
  }
  else if (suaraKeras)
  {
    statusBayi =
      "BAYI MENANGIS";
  }
  else if (gerakanAktif)
  {
    statusBayi =
      "BAYI GELISAH";
  }

  // ==========================
  // KIRIM KE PYTHON
  // ==========================

  kirimKeServer(
    amplitude,
    motionScore
  );

  // ==========================
  // KIRIM KE BLYNK
  // ==========================

  Blynk.virtualWrite(
    V0,
    statusBayi
  );

  Blynk.virtualWrite(
    V1,
    amplitude
  );

  Blynk.virtualWrite(
    V2,
    motionScore
  );

  // ==========================
  // SERIAL MONITOR
  // ==========================

  Serial.print(
    "Amplitude : "
  );

  Serial.print(
    amplitude
  );

  Serial.print(
    " | MotionCounter : "
  );

  Serial.print(
    motionCounter
  );

  Serial.print(
    " | MotionScore : "
  );

  Serial.print(
    motionScore
  );

  Serial.print(
    " | Status : "
  );

  Serial.println(
    statusBayi
  );

  // ==========================
  // RESET COUNTER
  // ==========================

  if (
    millis() -
    lastMotionReset >=
    10000
  )
  {
    motionCounter = 0;

    lastMotionReset =
      millis();

    Serial.println(
      "Motion Counter Reset"
    );
  }
}

// ======================================================
// SETUP
// ======================================================

void setup()
{
  Serial.begin(115200);

  pinMode(
    PIR_PIN,
    INPUT
  );

  setupI2S();

  Serial.println();
  Serial.println(
    "Connecting WiFi..."
  );

  Blynk.begin(
    BLYNK_AUTH_TOKEN,
    ssid,
    pass
  );

  timer.setInterval(
    2000L,
    prosesSistem
  );

  Serial.println(
    "System Ready"
  );
}

// ======================================================
// LOOP
// ======================================================

void loop()
{
  Blynk.run();

  timer.run();

  updateMotionCounter();
}