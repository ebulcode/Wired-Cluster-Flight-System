#!/bin/bash
#
# Project: Wired-Cluster-Flight-System
# Author: ebulcode
# Date: 2024-06-23
# Description: This script automates the startup of all distributed nodes
# for the flight system. It SSHes into each node and starts the
# respective Python scripts in the background.
#

# deploy_and_start.sh
# Bu betik, Wired-Cluster-Flight-System'in tüm yazılım düğümlerini (node)
# tek bir komutla başlatmak için tasarlanmıştır. Ana Beyin (Redmi) üzerinde
# çalıştırılmalıdır. Diğer düğümlere SSH ile bağlanıp ilgili betikleri
# arka planda başlatır, en son kendi üzerinde ana kontrol yazılımını çalıştırır.

# --- Yapılandırma ---
# Düğümlerin RNDIS (USB Tethering) ağı üzerindeki IP adresleri.
# Bu IP'lerin ve SSH anahtar tabanlı (parolasız) erişimin önceden
# ayarlanmış olduğu varsayılmaktadır.
ETAB5_IP="192.168.42.129"
A9_IP="192.168.42.180"
S6_IP="192.168.42.210"

# Düğümlerdeki proje ana dizini
PROJECT_DIR="~/Wired-Cluster-FS"
VENV_ACTIVATOR="source $PROJECT_DIR/venv/bin/activate"

# --- Başlatma Fonksiyonları ---

start_blackbox() {
    echo "[1/4] E-Tab 5 (Blackbox Node) başlatılıyor..."
    ssh "root@$ETAB5_IP" "cd $PROJECT_DIR && $VENV_ACTIVATOR && nohup python nodes/blackbox_node_etab/cloud_crypto_logger.py > blackbox.log 2>&1 &"
    if [ $? -eq 0 ]; then
        echo "    -> Başarılı: Kriptolu loglama betiği arka planda başlatıldı."
    else
        echo "    -> HATA: Blackbox Node ile iletişim kurulamadı veya betik başlatılamadı."
        exit 1
    fi
}

start_vision() {
    echo "[2/4] A9 (Vision Node) başlatılıyor..."
    ssh "root@$A9_IP" "cd $PROJECT_DIR && $VENV_ACTIVATOR && nohup python nodes/vision_node_a9/visual_odometry.py > vision.log 2>&1 &"
    if [ $? -eq 0 ]; then
        echo "    -> Başarılı: Visual Odometry betiği arka planda başlatıldı."
    else
        echo "    -> HATA: Vision Node ile iletişim kurulamadı veya betik başlatılamadı."
        exit 1
    fi
}

start_imu() {
    echo "[3/4] S6 (IMU Node) başlatılıyor..."
    ssh "root@$S6_IP" "cd $PROJECT_DIR && $VENV_ACTIVATOR && nohup python nodes/imu_node_s6/sensor_stream.py > imu.log 2>&1 &"
    if [ $? -eq 0 ]; then
        echo "    -> Başarılı: IMU sensör akışı betiği arka planda başlatıldı."
    else
        echo "    -> HATA: IMU Node ile iletişim kurulamadı veya betik başlatılamadı."
        exit 1
    fi
    # Sensörlerin stabil hale gelmesi için kısa bir bekleme
    sleep 2
}

start_main_brain() {
    echo "[4/4] Redmi (Master Brain) başlatılıyor..."
    echo "    -> Ana kontrol döngüsü devralınıyor. Loglar bu ekrana basılacak."
    echo "------------------------------------------------------------------"
    cd "$PROJECT_DIR" || exit
    $VENV_ACTIVATOR
    python nodes/master_node_redmi/main_brain.py
}

# --- Ana Betik Akışı ---

echo "==============================================="
echo "   Wired-Cluster-Flight-System Başlatılıyor"
echo "==============================================="
echo "Sistem ayağa kalkıyor, üstadım..."
echo ""

start_blackbox
start_vision
start_imu

echo ""
echo "Tüm harici düğümler başarıyla başlatıldı."
echo ""

start_main_brain

echo ""
echo "------------------------------------------------------------------"
echo "Ana Beyin betiği sonlandırıldı. Sistem kapatıldı."
echo "==============================================="
