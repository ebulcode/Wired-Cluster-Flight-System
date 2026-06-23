#
# Project: Wired-Cluster-Flight-System
# Author: ebulcode
# Date: 2024-06-23
# Description: This script runs on the E-Tab 5 (Blackbox Node).
# It gathers telemetry, encrypts it with AES-256, and sends it
# to a remote cloud server for secure logging.
#

# cloud_crypto_logger.py
# Cihaz: E-Tab 5
# Görev: Blackbox Node (Kriptolu Karakutu)
# Bu betik, "karakutu" görevi görür. Uçuş telemetri verilerini toplar,
# AES-256 ile şifreler (config.py'den alınan anahtarla) ve 4.5G/5G mobil
# bağlantı üzerinden uzak bir bulut sunucusuna güvenli bir şekilde gönderir.

import socket
import time
import json
from cryptography.fernet import Fernet
import threading
import queue
import sys
import os

# Projenin kök dizinini Python yoluna ekle
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
import config

# --- Kriptografi Kurulumu ---
# Şifreleme anahtarı ve paketi merkezi config dosyasından alınır.
cipher_suite = Fernet(config.ENCRYPTION_KEY)

# --- Asenkron Gönderim için Kuyruk ---
# Kuyruk boyutu da config'den okunabilir, şimdilik sabit bırakıldı.
log_queue = queue.Queue(maxsize=100)

def encrypt_and_log(data_packet):
    """Veriyi JSON formatına, sonra byte'a çevirir, şifreler ve kuyruğa ekler."""
    try:
        data_bytes = json.dumps(data_packet, separators=(',', ':')).encode('utf-8')
        encrypted_data = cipher_suite.encrypt(data_bytes)
        log_queue.put_nowait(encrypted_data)
    except queue.Full:
        print("UYARI: Log gönderme kuyruğu dolu. Bir log paketi atlandı.")
    except Exception as e:
        print(f"HATA: Veri şifrelenirken veya kuyruğa eklenirken hata: {e}")

def udp_sender_worker():
    """Kuyruktaki verileri alıp UDP üzerinden gönderen worker thread."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        server_address = (config.CLOUD_SERVER_IP, config.CRYPTO_LOG_PORT)
        print(f"UDP gönderici thread'i başlatıldı. Hedef: {config.CLOUD_SERVER_IP}:{config.CRYPTO_LOG_PORT}")
        while True:
            try:
                encrypted_packet = log_queue.get()
                sock.sendto(encrypted_packet, server_address)
                log_queue.task_done()
            except Exception as e:
                print(f"HATA: Buluta log gönderilemedi - {e}")
                time.sleep(5) # Hata durumunda bekle

def simulate_telemetry_gathering():
    """
    Uçağın çeşitli sensörlerinden telemetri verilerini toplamayı simüle eder.
    """
    telemetry = {
        'timestamp': time.time(),
        'flight_mode': 'AUTO',
        'gps_fix': 0,
        'position_vo': [-10.5, 5.2, 15.1],
        'attitude': {'roll': 1.2, 'pitch': -0.5, 'yaw': 150.3},
        'battery_voltage': 14.8,
        'cpu_temp': 55.2,
        'failsafe_status': 'NONE'
    }
    return telemetry

def main():
    # Kullanıcıyı şifreleme anahtarı hakkında bilgilendir.
    config.print_encryption_key()

    sender_thread = threading.Thread(target=udp_sender_worker, daemon=True)
    sender_thread.start()

    print("Karakutu (Cloud Crypto Logger) başlatıldı. Loglama döngüsüne giriliyor...")
    while True:
        try:
            current_telemetry = simulate_telemetry_gathering()
            encrypt_and_log(current_telemetry)
            time.sleep(config.LOG_INTERVAL_S)
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Ana döngüde beklenmedik bir hata oluştu: {e}")
            time.sleep(5)

    print("\nProgram sonlandırılıyor. Kuyruktaki kalan loglar gönderiliyor...")
    log_queue.join()
    print("Tüm işlemler tamamlandı. Çıkılıyor.")

if __name__ == "__main__":
    main()