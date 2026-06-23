#
# Project: Wired-Cluster-Flight-System
# Author: ebulcode
# Date: 2024-06-23
# Description: This is the Master Brain of the flight system, running on the Redmi node.
# It aggregates sensor data, runs the PID control loop, and issues commands to the ESP32.
#

# main_brain.py
# Bu betik, sistemin beyni olarak Redmi cihazında çalışır.
# Görevi, diğer düğümlerden (IMU, Vision) gelen sensör verilerini toplamak,
# bu verilere dayanarak anlık uçuş kararları vermek (PID kontrolü) ve
# motorlara gönderilecek komutları hesaplamaktır.
# Ayrıca, veri akışındaki anormallikleri tespit eden bir Failsafe mekanizması içerir.
# Hesaplanan motor PWM değerleri, seri port üzerinden ESP32'ye gönderilir.

import socket
import time
import serial
import threading
import pickle
import sys
import os

# Projenin kök dizinini Python yoluna ekle
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
import config

# --- Global Değişkenler ---
last_imu_data_time = 0
last_vo_data_time = 0
imu_data = None
vo_data = None
failsafe_active = False
lock = threading.Lock()

# --- Seri Port Kurulumu ---
try:
    ser = serial.Serial(config.SERIAL_PORT, config.SERIAL_BAUD_RATE, timeout=0.1)
    print(f"Seri port {config.SERIAL_PORT} @ {config.SERIAL_BAUD_RATE} bps açıldı.")
except serial.SerialException as e:
    print(f"KRİTİK HATA: Seri port {config.SERIAL_PORT} açılamadı: {e}")
    ser = None  # Seri portu None olarak ayarla, ana döngüde kontrol edilecek.

# --- UDP Dinleyici Fonksiyonları ---
def imu_listener():
    global last_imu_data_time, imu_data
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        # "0.0.0.0" tüm arayüzlerden dinle anlamına gelir.
        sock.bind(("0.0.0.0", config.IMU_DATA_PORT))
        print(f"IMU verisi için UDP port {config.IMU_DATA_PORT} dinleniyor...")
        while True:
            data, _ = sock.recvfrom(1024)
            with lock:
                imu_data = pickle.loads(data)
                last_imu_data_time = time.time()

def vo_listener():
    global last_vo_data_time, vo_data
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("0.0.0.0", config.VISION_DATA_PORT))
        print(f"Visual Odometry verisi için UDP port {config.VISION_DATA_PORT} dinleniyor...")
        while True:
            data, _ = sock.recvfrom(1024)
            with lock:
                vo_data = pickle.loads(data)
                last_vo_data_time = time.time()

# --- PID Kontrolcüsü ---
def pid_controller(current_attitude, desired_attitude):
    roll = current_attitude.get('roll', 0)
    pitch = current_attitude.get('pitch', 0)
    
    error_roll = 0 - roll
    error_pitch = 0 - pitch
    
    # PID katsayıları config dosyasından okunur
    output_roll = config.PID_KP * error_roll
    output_pitch = config.PID_KP * error_pitch
    
    throttle = 1500 
    
    # Motor PWM değerlerini hesapla (X konfigürasyonu için)
    pwm1 = throttle - output_pitch + output_roll
    pwm2 = throttle - output_pitch - output_roll
    pwm3 = throttle + output_pitch + output_roll
    pwm4 = throttle + output_pitch - output_roll
    
    pwms = [pwm1, pwm2, pwm3, pwm4]
    # PWM değerlerini config dosyasındaki aralığa sınırla
    pwms = [max(config.PWM_IDLE, min(p, config.PWM_MAX)) for p in pwms]
    
    return [int(p) for p in pwms]

# --- Ana Kontrol Döngüsü ---
def main():
    global failsafe_active
    
    threading.Thread(target=imu_listener, daemon=True).start()
    threading.Thread(target=vo_listener, daemon=True).start()
    
    print("Ana Beyin (Main Brain) kontrol döngüsü başlatıldı.")
    
    while True:
        current_time = time.time()
        
        with lock:
            if (current_time - last_imu_data_time) > config.BRAIN_FAILSAFE_TIMEOUT:
                if not failsafe_active:
                    print(f"UYARI: {config.BRAIN_FAILSAFE_TIMEOUT} saniyedir IMU verisi alınamadı! Failsafe aktif!")
                    failsafe_active = True
                
                motor_pwms = [config.PWM_IDLE] * 4
            else:
                if failsafe_active:
                    print("BİLGİ: IMU verisi tekrar alındı. Failsafe devre dışı.")
                    failsafe_active = False
                
                if imu_data:
                    desired_attitude = {'roll': 0, 'pitch': 0, 'yaw': 0}
                    motor_pwms = pid_controller(imu_data['attitude'], desired_attitude)
                else:
                    motor_pwms = [config.PWM_IDLE] * 4
        
        if ser and ser.is_open:
            command = f"<{','.join(map(str, motor_pwms))}>\n"
            ser.write(command.encode('ascii'))
        else:
            if not failsafe_active:
                print("HATA: Seri port kapalı. PWM sinyalleri gönderilemiyor!")

        time.sleep(0.02) # ~50Hz kontrol döngüsü

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nProgram sonlandırılıyor.")
        if ser and ser.is_open:
            command = f"<{','.join(map(str, [config.PWM_IDLE] * 4))}>\n"
            ser.write(command.encode('ascii'))
            time.sleep(0.1)
            ser.close()
            print("Seri port kapatıldı.")
    except Exception as e:
        print(f"Ana döngüde KRİTİK HATA: {e}")
        if ser and ser.is_open:
            command = f"<{','.join(map(str, [config.PWM_IDLE] * 4))}>\n"
            ser.write(command.encode('ascii'))
            ser.close()