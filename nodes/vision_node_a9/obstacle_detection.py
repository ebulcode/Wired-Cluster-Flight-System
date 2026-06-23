# -*- coding: utf-8 -*-
"""
Vision Node (A9) - Obstacle Detection

Bu script, bir Android telefon (veya benzeri bir Linux tabanlı cihaz) üzerinde çalışarak
sahte (mock) engel algılama verileri üretir ve bu verileri UDP protokolü üzerinden
ana kontrolcüye (Master Node) gönderir.

Gerçek bir implementasyonda, bu script bir kamera görüntüsünü işleyerek (örneğin
OpenCV veya TensorFlow Lite ile) çevredeki engelleri tespit ederdi. Bu simülasyon
amaçlı script, donanım ve kütüphane bağımlılığını ortadan kaldırmak için rastgele
metin tabanlı durum mesajları üretir.

Çalışma Frekansı: 10Hz (Her 100 milisaniyede bir veri paketi gönderir)
"""

import socket
import time
import random

# --- Yapılandırma ---
MASTER_IP = "192.168.42.1"      # Master Node'un (Redmi) IP adresi
MASTER_PORT = 5002              # Master Node'un Vision verilerini dinlediği port
SEND_FREQUENCY = 10             # Veri gönderme frekansı (Hz)
OBSTACLE_STATES = [
    "TEMIZ",
    "TEMIZ",
    "TEMIZ",
    "TEMIZ",
    "SOLDA_ENGEL",
    "SAGDA_ENGEL"
] # Olasılıkları ayarlamak için "TEMIZ" daha fazla eklenmiştir.

# --- UDP Soket Kurulumu ---
try:
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    print(f"UDP soketi başarıyla oluşturuldu. Master Node'a veri gönderilecek: {MASTER_IP}:{MASTER_PORT}")
except socket.error as err:
    print(f"Soket oluşturulamadı. Hata: {err}")
    exit()

# --- Ana Döngü ---
def main_loop():
    """
    Sonsuz bir döngü içinde rastgele engel durumları seçer ve bunları
    belirlenen frekansta UDP üzerinden gönderir.
    """
    interval = 1.0 / SEND_FREQUENCY
    print(f"Veri gönderimi {SEND_FREQUENCY}Hz frekansla başlıyor (her {interval:.3f} saniyede bir)...")

    last_sent_time = 0
    message_to_send = "TEMIZ"

    while True:
        try:
            current_time = time.time()

            # Her 5 saniyede bir yeni bir durum seç.
            # Bu, durumların çok hızlı değişmesini engelleyerek daha gerçekçi bir senaryo oluşturur.
            if current_time - last_sent_time > 5.0:
                message_to_send = random.choice(OBSTACLE_STATES)
                print(f"Yeni durum seçildi: {message_to_send}")
                last_sent_time = current_time

            # 1. Veriyi Gönderme
            # String'i byte dizisine çevirip (encode) UDP paketi olarak gönderiyoruz.
            client_socket.sendto(message_to_send.encode('utf-8'), (MASTER_IP, MASTER_PORT))

            # print(f"Gönderildi: {message_to_send}") # Debug için

            # 2. Frekansı Sabitleme
            time.sleep(interval)

        except KeyboardInterrupt:
            # Ctrl+C ile program sonlandırıldığında soketi kapat.
            print("\nProgram sonlandırılıyor. Soket kapatılıyor.")
            client_socket.close()
            break
        except Exception as e:
            print(f"Bir hata oluştu: {e}")
            time.sleep(1) # Hata sonrası kısa bir bekleme


if __name__ == "__main__":
    main_loop()
