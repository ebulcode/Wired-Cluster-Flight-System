#
# Project: Wired-Cluster-Flight-System
# Author: ebulcode
# Date: 2024-06-23
# Description: Central configuration file for the entire flight system.
# All network, serial, and flight parameters are defined here.
#

# config.py
# Bu dosya, "Wired-Cluster-Flight-System" projesinin tüm yapılandırma
# ayarlarını merkezi bir yerde toplar. Farklı düğümlerdeki (node) betikler,
# IP adresi, port gibi ayarları bu dosyadan okur.

import time
from cryptography.fernet import Fernet

# --- AĞ YAPILANDIRMASI ---
# Bu IP adreslerini kendi ağ yapılandırmanıza göre değiştirin.
# "0.0.0.0" adresi, sunucu betiklerinin mevcut tüm ağ arayüzlerinden
# gelen bağlantıları kabul etmesini sağlar.
MASTER_BRAIN_IP = "192.168.1.100"  # Redmi (Master Brain) cihazının IP adresi
CLOUD_SERVER_IP = "203.0.113.42"   # İnternet'teki uzak bulut sunucusunun IP adresi

# UDP Portları
IMU_DATA_PORT = 5001         # S6 (IMU) -> Redmi (Brain)
VISION_DATA_PORT = 5002      # A9 (Vision) -> Redmi (Brain)
CRYPTO_LOG_PORT = 9999       # E-Tab 5 (Blackbox) -> Bulut Sunucu

# --- SERİ İLETİŞİM (MASTER BRAIN -> ESP32) ---
# ESP32'nin bağlı olduğu seri port. Linux'ta genellikle /dev/ttyUSB0 veya /dev/ttyACM0 olur.
SERIAL_PORT = '/dev/ttyUSB0'
SERIAL_BAUD_RATE = 115200  # ESP32 kodundaki `SERIAL_BAUD_RATE` ile aynı olmalı!

# --- UÇUŞ KONTROL PARAMETRELERİ ---
# PID katsayıları (şimdilik sadece P kullanılıyor)
PID_KP = 25.0
PID_KI = 0.0
PID_KD = 0.0

# PWM Sinyal Aralıkları
PWM_IDLE = 1000  # Motorların durma/rölanti değeri (ESC'ye göre kalibre edilmeli)
PWM_MAX = 2000   # Motorların maksimum güç değeri

# --- GÜVENLİK (FAILSAFE) AYARLARI ---
# Master Brain'in ne kadar süre veri alamazsa Failsafe'i tetikleyeceği (saniye)
BRAIN_FAILSAFE_TIMEOUT = 0.5

# ESP32'nin ne kadar süre seri komut alamazsa donanımsal Failsafe'i tetikleyeceği (milisaniye)
# Bu değerin ESP32 kodundaki `WATCHDOG_TIMEOUT` ile aynı olması şiddetle tavsiye edilir.
ESP32_WATCHDOG_TIMEOUT_MS = 1000

# --- KARAKUTU (BLACKBOX) AYARLARI ---
LOG_INTERVAL_S = 0.5  # Saniyede kaç defa kriptolu log gönderileceği

# DİKKAT: GÜVENLİK UYARISI
# Gerçek bir uygulamada bu anahtar ASLA kodun içinde bırakılmaz.
# Güvenli bir ortam değişkeninden, donanım güvenlik modülünden (HSM) veya
# bir anahtar yönetim servisinden (KMS) alınmalıdır.
# Bu anahtar, karakutu verilerini okuyacak olan bulut sunucusunda da bulunmalıdır.
# `.gitignore` dosyası, `config.py`'yi repoya göndermemek üzere ayarlanabilir.
ENCRYPTION_KEY = Fernet.generate_key()

# --- SENSÖR VE SİMÜLASYON AYARLARI ---
VISION_FRAME_RATE = 30 # Saniyede işlenecek kare (FPS)

# --- Fonksiyonlar ---
# Kripto anahtarını yazdırmak için yardımcı fonksiyon
def print_encryption_key():
    """Geçici oturum için oluşturulan şifreleme anahtarını konsola basar."""
    print("="*50)
    print("DİKKAT: Geçici KARAKUTU şifreleme anahtarı oluşturuldu.")
    print("Sunucu tarafında da aynı anahtar kullanılmalıdır!")
    print(f"Anahtar (Base64): {ENCRYPTION_KEY.decode()}")
    print("="*50)

if __name__ == '__main__':
    # Bu dosya doğrudan çalıştırıldığında, önemli ayarları gösterir.
    print("Proje Yapılandırma Dosyası (`config.py`)")
    print(f"  - Master Brain IP: {MASTER_BRAIN_IP}")
    print(f"  - IMU Port: {IMU_DATA_PORT}, Vision Port: {VISION_DATA_PORT}")
    print(f"  - Seri Port (ESP32 için): {SERIAL_PORT} @ {SERIAL_BAUD_RATE} bps")
    print_encryption_key()
