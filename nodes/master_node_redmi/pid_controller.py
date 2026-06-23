# -*- coding: utf-8 -*-
"""
Master Node (Redmi) - PID Controller

Bu script, sistemin beyni olarak çalışır. İki farklı UDP portunu dinleyerek
IMU (S6) ve Vision (A9) nodelarından gelen verileri toplar. Bu verileri
işleyerek bir PID (Proportional-Integral-Derivative) kontrol algoritması
aracılığıyla motorlara gönderilecek PWM sinyal değerlerini hesaplar.

Ayrıca, siber-fiziksel bir güvenlik mekanizması (failsafe) içerir. Vision
node'dan bir engel algılandığı bilgisi gelirse, motorları anında güvenli
bir duruma (minimum PWM) çeker.

Hesaplanan motor değerleri, seri (UART) port üzerinden ESP32 aktüatör
köprüsüne gönderilir.

Özellikler:
- Çoklu iş parçacığı (multithreading) ile eş zamanlı veri alımı.
- Gerçek zamanlı PID kontrolü (50Hz).
- Engel algılamaya dayalı Failsafe mekanizması.
- PySerial ile donanıma (ESP32) seri veri yazma.
"""

import socket
import threading
import time
import serial

# --- Global Değişkenler (Thread'ler arası iletişim için) ---
# Bu değişkenler, farklı thread'ler tarafından aynı anda yazılıp okunacağı için
# thread-safe mekanizmalar (örneğin Lock) ile korunmalıdır.
data_lock = threading.Lock()
# Gelen ham sensör verileri
latest_imu_data = {"pitch": 0.0, "roll": 0.0}
latest_vision_data = "TEMIZ"
# Son işlem zamanları (timeout kontrolü için)
last_imu_update_time = time.time()
last_vision_update_time = time.time()

# --- Yapılandırma ---
# Ağ Ayarları
IMU_LISTEN_IP = "0.0.0.0"   # Tüm arayüzlerden dinle
IMU_LISTEN_PORT = 5001
VISION_LISTEN_IP = "0.0.0.0"
VISION_LISTEN_PORT = 5002

# Seri Port Ayarları
SERIAL_PORT = '/dev/ttyUSB0'
BAUD_RATE = 115200

# PID Kontrol Ayarları
KP = 10.0  # Oransal kazanç (P) - Anlık hataya tepki
KI = 0.5   # İntegral kazanç (I) - Geçmiş hataları telafi et
KD = 3.0   # Türevsel kazanç (D) - Gelecekteki hatayı öngör
PID_FREQ = 50 # PID döngü frekansı (Hz)
SET_POINT = 0.0 # Hedef denge noktası (derece)

# Motor PWM Değerleri
PWM_MIN = 1000  # Motorun durduğu veya minimum devirde döndüğü değer
PWM_IDLE = 1100 # Motorun boşta çalıştığı değer
PWM_MAX = 2000  # Motorun maksimum devirde döndüğü değer
PWM_FAILSAFE = 1000 # Failsafe durumunda motorların çekileceği değer

# --- UDP Sunucu Fonksiyonları ---

def udp_server_imu():
    """IMU (S6) verilerini dinleyen ve global değişkeni güncelleyen thread fonksiyonu."""
    global latest_imu_data, last_imu_update_time
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((IMU_LISTEN_IP, IMU_LISTEN_PORT))
    print(f"IMU sunucusu başlatıldı. Dinlenen port: {IMU_LISTEN_IP}:{IMU_LISTEN_PORT}")

    while True:
        try:
            data, addr = server_socket.recvfrom(1024)
            message = data.decode('utf-8')
            # Gelen "P:değer,R:değer" formatını parse et
            parts = message.split(',')
            pitch_str = parts[0].split(':')[1]
            roll_str = parts[1].split(':')[1]
            
            with data_lock:
                latest_imu_data["pitch"] = float(pitch_str)
                latest_imu_data["roll"] = float(roll_str)
                last_imu_update_time = time.time()

        except (IndexError, ValueError) as e:
            print(f"[IMU Sunucusu] Gelen veri formatı hatalı: {message} - Hata: {e}")
        except Exception as e:
            print(f"[IMU Sunucusu] Bir hata oluştu: {e}")

def udp_server_vision():
    """Vision (A9) verilerini dinleyen ve global değişkeni güncelleyen thread fonksiyonu."""
    global latest_vision_data, last_vision_update_time
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((VISION_LISTEN_IP, VISION_LISTEN_PORT))
    print(f"Vision sunucusu başlatıldı. Dinlenen port: {VISION_LISTEN_IP}:{VISION_LISTEN_PORT}")

    while True:
        try:
            data, addr = server_socket.recvfrom(1024)
            message = data.decode('utf-8').strip()
            
            with data_lock:
                latest_vision_data = message
                last_vision_update_time = time.time()

        except Exception as e:
            print(f"[Vision Sunucusu] Bir hata oluştu: {e}")

# --- PID Kontrol ve Ana Döngü ---

def pid_controller_and_serial_writer():
    """Ana kontrol döngüsü. PID hesaplamalarını yapar ve seri porta yazar."""
    
    # PID için değişkenler
    integral = 0.0
    previous_error = 0.0
    
    # Seri portu başlatma
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"Seri port {SERIAL_PORT} @ {BAUD_RATE} baud rate ile açıldı.")
    except serial.SerialException as e:
        print(f"Kritik Hata: Seri port {SERIAL_PORT} açılamadı. {e}")
        print("Program sonlandırılıyor. ESP32 bağlı mı ve doğru port seçili mi?")
        return # Fonksiyondan çık, programı bitir.

    interval = 1.0 / PID_FREQ
    
    while True:
        loop_start_time = time.time()
        
        # Thread-safe bir şekilde global verileri kopyala
        with data_lock:
            current_pitch = latest_imu_data["pitch"]
            current_vision_status = latest_vision_data
            imu_timeout = (time.time() - last_imu_update_time) > 1.0 # 1 saniye
            vision_timeout = (time.time() - last_vision_update_time) > 6.0 # 6 saniye (5sn'de bir veri geliyor)

        # --- Failsafe Mekanizması ---
        # 1. Engel Algılama: Vision'dan "ENGEL" durumu gelirse motorları durdur.
        # 2. Timeout: IMU veya Vision verisi belirli bir süredir gelmiyorsa motorları durdur.
        if "ENGEL" in current_vision_status or imu_timeout or vision_timeout:
            m1_pwm = PWM_FAILSAFE
            m2_pwm = PWM_FAILSAFE
            if "ENGEL" in current_vision_status:
                print(f"[FAILSAFE] Engel algılandı! Motorlar {PWM_FAILSAFE} PWM'e çekildi.")
            if imu_timeout:
                print(f"[FAILSAFE] IMU verisi zaman aşımına uğradı! Motorlar durduruldu.")
            if vision_timeout:
                print(f"[FAILSAFE] Vision verisi zaman aşımına uğradı! Motorlar durduruldu.")
        else:
            # --- PID Hesaplaması (Pitch ekseni için) ---
            error = SET_POINT - current_pitch
            
            # İntegral terimi
            integral += error * interval
            # İntegral wind-up'ı önlemek için sınırlama
            integral = max(min(integral, 200), -200)

            # Türev terimi
            derivative = (error - previous_error) / interval
            
            # PID çıkışı
            pid_output = (KP * error) + (KI * integral) + (KD * derivative)
            
            previous_error = error
            
            # --- Motor Çıkışlarını Hesaplama ---
            # Bu basit quad-X konfigürasyonunda, pitch kontrolü için
            # ön ve arka motorların hızları zıt yönlerde değiştirilir.
            # Burada M1 ve M2'yi bir tilt mekanizması olarak varsayıyoruz.
            base_pwm = PWM_IDLE
            
            # PID çıkışını PWM aralığına haritala
            m1_pwm = base_pwm + pid_output
            m2_pwm = base_pwm - pid_output
            
            # PWM değerlerini güvenli aralıkta sınırla
            m1_pwm = max(min(int(m1_pwm), PWM_MAX), PWM_MIN)
            m2_pwm = max(min(int(m2_pwm), PWM_MAX), PWM_MIN)

        # --- Veriyi Seri Porta Yazma ---
        serial_message = f"M1:{m1_pwm},M2:{m2_pwm}\n"
        try:
            ser.write(serial_message.encode('utf-8'))
            print(f"Pitch: {current_pitch:+.2f} | Vision: {current_vision_status} -> PWM-> M1:{m1_pwm}, M2:{m2_pwm}")
        except serial.SerialException as e:
            print(f"Seri porta yazma hatası: {e}")
            # Bu durumda yeniden bağlanmayı denemek mantıklı olabilir.
        
        # Döngü frekansını sabitle
        elapsed_time = time.time() - loop_start_time
        sleep_time = interval - elapsed_time
        if sleep_time > 0:
            time.sleep(sleep_time)

# --- Ana Program ---
if __name__ == "__main__":
    # Arka plan thread'lerini başlat
    imu_thread = threading.Thread(target=udp_server_imu, daemon=True)
    vision_thread = threading.Thread(target=udp_server_vision, daemon=True)
    
    imu_thread.start()
    vision_thread.start()
    
    print("Ana kontrol döngüsü başlatılıyor...")
    # Ana thread'de PID kontrolcüsünü çalıştır
    pid_controller_and_serial_writer()

    print("Program sonlandırıldı.")
