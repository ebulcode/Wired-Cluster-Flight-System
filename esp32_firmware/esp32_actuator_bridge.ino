/**
 * ESP32 Actuator Bridge
 *
 * Bu firmware, ESP32 geliştirme kartını bir aktüatör köprüsüne dönüştürür.
 * Ana kontrolcüden (Master Node - Redmi) seri (UART) üzerinden gelen PWM
 * komutlarını dinler, bu komutları parse eder ve donanımsal PWM sinyallerine
 * çevirerek motorları (ESC'ler aracılığıyla) sürer.
 *
 * Haberleşme Protokolü:
 * - Baud Rate: 115200
 * - Format: "M1:xxxx,M2:xxxx\n" (newline karakteri ile sonlanır)
 *   - xxxx: 1000 ile 2000 arasında bir PWM değeri.
 *
 * Donanım:
 * - Pin 18: Motor 1 için PWM sinyal çıkışı
 * - Pin 19: Motor 2 için PWM sinyal çıkışı
 * - ESP32'nin RX0 pini, ana kontrolcünün TX pinine bağlanmalıdır.
 * - Ortak Toprak (Common Ground) bağlantısı kritik öneme sahiptir!
 *
 * Kütüphaneler:
 * - ESP32Servo: ESP32'nin donanım PWM yeteneklerini kullanarak daha stabil
 *   ve hassas servo/ESC sinyalleri üretmek için kullanılır.
 *   PlatformIO.ini dosyasına `madhepha/ESP32Servo@^0.9.0` eklenerek veya
 *   Arduino Kütüphane Yöneticisi'nden kurulabilir.
 */

#include <ESP32Servo.h>

// --- Pin Yapılandırması ---
const int MOTOR1_PIN = 18; // Motor 1 sinyal pini
const int MOTOR2_PIN = 19; // Motor 2 sinyal pini

// --- PWM Sınırları ---
// Bu değerler, ESC'lerin kalibrasyonuna göre ayarlanmalıdır.
const int PWM_MIN = 1000; // Minimum sinyal (genellikle motor stop)
const int PWM_MAX = 2000; // Maksimum sinyal (tam gaz)

// --- Servo Nesneleri Oluşturma ---
// ESP32Servo kütüphanesi, ESC'leri sürmek için de idealdir.
Servo motor1;
Servo motor2;

// --- Kurulum Fonksiyonu ---
// Bu fonksiyon, ESP32 başlatıldığında sadece bir kez çalışır.
void setup() {
  // Seri haberleşmeyi başlat
  Serial.begin(115200);
  Serial.println("ESP32 Actuator Bridge baslatildi. Komut bekleniyor...");

  // Servo (ESC) nesnelerini pinlere ata
  // allow for allocation of all timers
  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);
  ESP32PWM::allocateTimer(2);
  ESP32PWM::allocateTimer(3);

  // Standart 50Hz PWM frekansı ve 1000-2000us aralığı ile ayarla
  motor1.attach(MOTOR1_PIN, PWM_MIN, PWM_MAX);
  motor2.attach(MOTOR2_PIN, PWM_MIN, PWM_MAX);

  // Güvenlik için başlangıçta motorları minimum sinyale çek
  motor1.writeMicroseconds(PWM_MIN);
  motor2.writeMicroseconds(PWM_MIN);
  Serial.println("Motorlar güvenlik için minimum sinyale (1000us) ayarlandi.");
}

// --- Ana Döngü ---
// Bu fonksiyon, setup() bittikten sonra sürekli olarak tekrarlanır.
void loop() {
  // Seri portta okunacak veri var mı diye kontrol et
  if (Serial.available() > 0) {
    // Veriyi newline karakterine ('\n') kadar oku
    String command = Serial.readStringUntil('\n');
    command.trim(); // Başındaki ve sonundaki boşlukları temizle

    // Gelen komutu parse et
    parseAndExecuteCommand(command);
  }
}

/**
 * @brief Gelen seri komutu ("M1:xxxx,M2:xxxx") parse eder ve motorları sürer.
 * @param command Seri porttan okunan string komut.
 */
void parseAndExecuteCommand(String command) {
  // Komutun M1 ile başlayıp başlamadığını kaba bir şekilde kontrol et
  if (command.startsWith("M1:")) {
    // "M1:" ve "M2:" arasındaki virgülü bul
    int commaIndex = command.indexOf(',');

    if (commaIndex > 0) {
      // M1 ve M2 değerlerini string olarak ayıkla
      String m1_str = command.substring(command.indexOf(':') + 1, commaIndex);
      String m2_str = command.substring(command.lastIndexOf(':') + 1);

      // String değerleri integer'a çevir
      int m1_pwm = m1_str.toInt();
      int m2_pwm = m2_str.toInt();
      
      // Gelen PWM değerlerini güvenli sınırlar içinde tut (constrain)
      // Bu, yazılım hatalarından kaynaklanabilecek tehlikeli motor davranışlarını önler.
      m1_pwm = constrain(m1_pwm, PWM_MIN, PWM_MAX);
      m2_pwm = constrain(m2_pwm, PWM_MIN, PWM_MAX);

      // Hesaplanan ve sınırlanan değerleri motorlara yaz
      motor1.writeMicroseconds(m1_pwm);
      motor2.writeMicroseconds(m2_pwm);

      // Debug için seri porta geri bildirim yazdırabiliriz
      // Serial.print("Gelen: " + command);
      // Serial.printf(" | Islenen: M1=%d, M2=%d\n", m1_pwm, m2_pwm);
    }
  }
}
