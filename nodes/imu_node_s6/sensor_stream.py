#
# Project: Wired-Cluster-Flight-System
# Author: ebulcode
# Date: 2024-06-23
# Description: This script runs on the Samsung S6 (IMU Node).
# Its sole purpose is to read from the Inertial Measurement Unit (IMU)
# sensor, package the data, and stream it via UDP to the Master Brain.
#

import socket
import time
import pickle
import sys
import os

# Projenin kök dizinini Python yoluna ekle
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
import config

# --- UDP Soket Kurulumu ---
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server_address = (config.MASTER_BRAIN_IP, config.IMU_DATA_PORT)
print(f"IMU sensör verisi, Master Brain'e ({config.MASTER_BRAIN_IP}:{config.IMU_DATA_PORT}) gönderilecek.")

def simulate_imu_reading():
    """
    Bu fonksiyon, gerçek bir IMU sensöründen (örn. MPU-6050) veri okumayı simüle eder.
    Gerçek bir implementasyonda, burada I2C veya SPI kütüphaneleri kullanılır.
    """
    # Mock IMU verileri: Hafif gürültülü, durağana yakın değerler
    mock_attitude = {
        'roll': time.time() % 0.5 - 0.25,  # -0.25 ve +0.25 arasında salınım
        'pitch': time.time() % 0.4 - 0.20, # -0.20 ve +0.20 arasında salınım
        'yaw': (time.time() * 5) % 360     # Yavaşça kendi etrafında dönme
    }
    
    data_packet = {
        'timestamp': time.time(),
        'attitude': mock_attitude
    }
    
    return pickle.dumps(data_packet)

def main():
    print("IMU sensör yayını başlatıldı.")
    # Sensör okuma hızı (200Hz)
    interval = 1.0 / 200 

    while True:
        start_time = time.time()
        
        serialized_data = simulate_imu_reading()

        try:
            sock.sendto(serialized_data, server_address)
        except Exception as e:
            print(f"HATA: IMU verisi gönderilemedi - {e}")

        elapsed_time = time.time() - start_time
        sleep_time = interval - elapsed_time
        if sleep_time > 0:
            time.sleep(sleep_time)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nProgram sonlandırıldı.")
    finally:
        sock.close()
        print("UDP soketi kapatıldı.")