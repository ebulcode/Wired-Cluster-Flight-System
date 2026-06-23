#
# Project: Wired-Cluster-Flight-System
# Author: ebulcode
# Date: 2024-06-23
# Description: This script runs on the Samsung A9 (Vision Node).
# It uses the camera to perform visual odometry, estimating the drone's
# position and streaming it to the Master Brain.
#

# visual_odometry.py
# Cihaz: Samsung A9
# Görev: Vision Node (Görsel Odometri Düğümü)
# Bu betik, kamera görüntülerini kullanarak uçağın hareketini tahmin eder (Visual Odometry).
# GPS'e bağımlılığı ortadan kaldırmak için kritik bir bileşendir.
# Hesaplanan konum verisi, UDP üzerinden Master Brain'e (Redmi) gönderilir.

import cv2
import numpy as np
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
server_address = (config.MASTER_BRAIN_IP, config.VISION_DATA_PORT)
print(f"Master Brain'e ({config.MASTER_BRAIN_IP}:{config.VISION_DATA_PORT}) UDP veri gönderimi başlatılıyor.")

# --- Visual Odometry Simülasyonu ---
# Gerçek bir Visual Odometry implementasyonu, özellik (feature) takibi
# (örn: SIFT, ORB) ve hareket tahmini (örn: RANSAC ile Essential Matrix ayrıştırması)
# gibi karmaşık adımlar içerir. Bu betik, bu sürecin konseptini simüle eder.

# Simülasyon için başlangıç pozisyonu ve rotasyon
current_pose = np.zeros((3, 1))  # [x, y, z] pozisyonu
current_rotation = np.eye(3)     # 3x3 Rotasyon matrisi

def simulate_visual_odometry(frame):
    """
    Bu fonksiyon, gelen her bir video karesi için hareket tahminini simüle eder.
    Gerçek dünyada, bu fonksiyonun içinde bir önceki ve şimdiki kare karşılaştırılarak
    hareket vektörü hesaplanırdı.
    """
    global current_pose, current_rotation

    # Mock hareket: Her adımda ileri ve hafif sağa doğru bir hareket simüle edelim.
    # Bu değerler, gerçek bir VO algoritmasından gelen çıktıyı temsil eder.
    translation_vector = np.array([[0.1], [0.01], [0]])  # x=10cm ileri, y=1cm sağa
    
    # Mock rotasyon: Z ekseninde hafif bir dönüş simüle edelim
    angle = np.deg2rad(0.5) # Her frame'de 0.5 derece dön
    rotation_matrix = np.array([[np.cos(angle), -np.sin(angle), 0],
                                [np.sin(angle),  np.cos(angle), 0],
                                [0,              0,             1]])

    # Pozisyonu ve rotasyonu güncelle
    current_pose += current_rotation.dot(translation_vector)
    current_rotation = current_rotation.dot(rotation_matrix)

    # Oluşturulan pozisyon ve rotasyon verisini bir pakete topla
    # 'pickle' ile Python nesnesini byte dizisine çeviriyoruz.
    data_packet = {
        'timestamp': time.time(),
        'position': current_pose.flatten().tolist(), # [x, y, z]
        'rotation': current_rotation.flatten().tolist() # 9 elemanlı liste
    }
    
    return pickle.dumps(data_packet)

def main():
    # Kamera akışını başlatmayı simüle ediyoruz.
    # Gerçek donanımda: cap = cv2.VideoCapture(0)
    # Simülasyon için sadece döngüyü çalıştırıyoruz.
    print("Kamera bulundu, Visual Odometry döngüsü başlatıldı.")
    
    interval = 1.0 / config.VISION_FRAME_RATE

    while True:
        start_time = time.time()
        
        # Gerçek donanımda burada `cap.read()` ile kare okunurdu.
        # Simülasyon için boş bir kare oluşturuyoruz.
        mock_frame = np.zeros((480, 640, 3), dtype=np.uint8)

        # Hareketi hesapla ve veri paketini oluştur
        serialized_data = simulate_visual_odometry(mock_frame)

        # Veriyi UDP üzerinden Master Node'a gönder
        try:
            sock.sendto(serialized_data, server_address)
            # print(f"Veri gönderildi: {len(serialized_data)} bytes") # Debug için
        except Exception as e:
            print(f"HATA: Veri gönderilemedi - {e}")

        # Döngüyü FRAME_RATE'e uygun şekilde yavaşlat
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