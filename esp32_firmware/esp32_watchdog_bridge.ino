/*
 * Project: Wired-Cluster-Flight-System
 * Author: ebulcode
 * Date: 2024-06-23
 * Description: This C++ code runs on the ESP32. It acts as a hardware-level
 * failsafe (watchdog) and translates serial commands from the Master Brain
 * into PWM signals for the ESCs.
 */

/*
 * esp32_watchdog_bridge.ino
 *
 * Bu kod, bir ESP32 kartında çalışarak, Master Node'dan (Redmi) seri (UART) 
 * üzerinden gelen PWM komutlarını okur ve bu komutları motor sürücülerine (ESC)
 * iletir.
 * 
 * En önemli görevi, bir "Watchdog Timer" (Bekçi Köpeği Zamanlayıcısı) işlevi
 * görmesidir. Eğer Master Node'dan belirli bir süre (1 saniye) boyunca geçerli
 * bir komut gelmezse (kablo kopması, Master'ın donması vb.), ESP32 kontrolü
 * devralır ve tüm motorları donanımsal olarak rölanti (1000us) seviyesine
 * çekerek potansiyel bir kazayı önler. Bu, yazılımsal Failsafe mekanizmasının
 * donanım katmanındaki sigortasıdır.
 */

#include <ESP32Servo.h>

// --- Konfigürasyon ---
#define SERIAL_BAUD_RATE 115200     // Master Node ile aynı olmalı
#define WATCHDOG_TIMEOUT 1000       // Milisaniye cinsinden (1 saniye)

#define PWM_FAILSAFE 1000           // Failsafe durumunda motorların PWM değeri
#define PWM_MIN 1000                // Minimum geçerli PWM değeri
#define PWM_MAX 2000                // Maksimum geçerli PWM değeri

// Motorların bağlı olduğu GPIO pinleri
const int motorPins[] = {13, 12, 14, 27}; 
const int NUM_MOTORS = 4;

// --- Global Değişkenler ---
Servo motorServos[NUM_MOTORS];
unsigned long lastCommandTime = 0;
bool failsafeActive = false;

void setup() {
  // Seri iletişimi başlat
  Serial.begin(SERIAL_BAUD_RATE);
  Serial.println("ESP32 Watchdog Bridge başlatıldı.");

  // Motor pinlerini ayarla ve servoları ata
  for (int i = 0; i < NUM_MOTORS; i++) {
    motorServos[i].attach(motorPins[i], PWM_MIN, PWM_MAX);
    // Başlangıçta motorları güvenli bir değere ayarla
    motorServos[i].writeMicroseconds(PWM_FAILSAFE); 
  }

  Serial.println("Motorlar Failsafe modunda başlatıldı.");
  lastCommandTime = millis(); // Zamanlayıcıyı başlat
}

void loop() {
  // Watchdog kontrolü
  if (millis() - lastCommandTime > WATCHDOG_TIMEOUT) {
    if (!failsafeActive) {
      Serial.println("UYARI: 1 saniyedir komut alınamadı! Donanımsal Failsafe aktif!");
      activateFailsafe();
      failsafeActive = true;
    }
  }

  // Seri porttan veri oku
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();

    // Gelen komutu işle
    parseAndApplyPwm(command);
  }
}

void parseAndApplyPwm(const String& cmd) {
  // Komut formatı: "<pwm1,pwm2,pwm3,pwm4>"
  if (cmd.startsWith("<") && cmd.endsWith(">")) {
    // Baştaki ve sondaki karakterleri kaldır
    String payload = cmd.substring(1, cmd.length() - 1);
    
    int pwms[NUM_MOTORS];
    int currentPwmIndex = 0;
    int lastDelimiterIndex = 0;

    for (int i = 0; i < payload.length(); i++) {
      if (payload.charAt(i) == ',') {
        if (currentPwmIndex < NUM_MOTORS) {
          pwms[currentPwmIndex++] = payload.substring(lastDelimiterIndex, i).toInt();
          lastDelimiterIndex = i + 1;
        }
      }
    }
    // Son PWM değerini de ekle
    if (currentPwmIndex < NUM_MOTORS) {
      pwms[currentPwmIndex] = payload.substring(lastDelimiterIndex).toInt();
    }

    // Eğer 4 PWM değeri de doğru şekilde okunduysa motorlara uygula
    if (currentPwmIndex == NUM_MOTORS - 1) {
      // Komut alındı, watchdog'u sıfırla ve failsafe'i devre dışı bırak
      lastCommandTime = millis();
      if (failsafeActive) {
        Serial.println("BİLGİ: Komut tekrar alındı. Failsafe devre dışı.");
        failsafeActive = false;
      }
      
      // Motorlara sinyalleri gönder
      for (int i = 0; i < NUM_MOTORS; i++) {
        // Gelen PWM değerini güvenlik aralığında sınırla
        int safe_pwm = constrain(pwms[i], PWM_MIN, PWM_MAX);
        motorServos[i].writeMicroseconds(safe_pwm);
      }
      // Serial.println("PWM uygulandı: " + payload); // Debug için
    } else {
      Serial.println("HATA: Geçersiz PWM komut formatı!");
    }
  }
}

void activateFailsafe() {
  // Tüm motorları Failsafe değerine ayarla
  for (int i = 0; i < NUM_MOTORS; i++) {
    motorServos[i].writeMicroseconds(PWM_FAILSAFE);
  }
}