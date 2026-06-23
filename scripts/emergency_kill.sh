#!/bin/bash
#
# Project: Wired-Cluster-Flight-System
# Author: ebulcode
# Date: 2024-06-23
# Description: This is an EMERGENCY kill switch. It immediately terminates
# all flight processes across the cluster and sends a hardware-level
# motor stop command to the ESP32 via serial.
#

# emergency_kill.sh
# ACİL DURUM DURDURMA BETİĞİ
# Bu betik, testler sırasında beklenmedik bir durum oluştuğunda tüm sistemi
# anında ve güvenli bir şekilde durdurmak için tasarlanmıştır.
# Tüm düğümlerdeki Python proseslerini sonlandırır ve ESP32'ye doğrudan
# motorları durdurma komutu gönderir.

# --- Yapılandırma ---
# Düğümlerin RNDIS (USB Tethering) ağı üzerindeki IP adresleri.
ETAB5_IP="192.168.42.129"
A9_IP="192.168.42.180"
S6_IP="192.168.42.210"

# ESP32'nin bağlı olduğu seri port
SERIAL_PORT="/dev/ttyUSB0"

# --- Acil Durdurma Fonksiyonları ---

kill_remote_nodes() {
    echo "[1/3] Uzak düğümlerdeki (S6, A9, E-Tab5) tüm Python prosesleri sonlandırılıyor..."
    
    # pkill, çalışan tüm python proseslerini bulup sonlandırır.
    ssh "root@$S6_IP" "pkill python"
    echo "    -> S6 (IMU Node) durduruldu."
    
    ssh "root@$A9_IP" "pkill python"
    echo "    -> A9 (Vision Node) durduruldu."
    
    ssh "root@$ETAB5_IP" "pkill python"
    echo "    -> E-Tab 5 (Blackbox Node) durduruldu."
}

kill_local_brain() {
    echo "[2/3] Yerel (Redmi) Ana Beyin prosesi sonlandırılıyor..."
    pkill -f main_brain.py
    echo "    -> Master Brain durduruldu."
}

send_serial_kill_signal() {
    echo "[3/3] ESP32'ye donanımsal motor durdurma sinyali gönderiliyor..."
    
    # stty komutu, seri port ayarlarını yapar. Bu, komutun doğru şekilde
    # gönderilmesini garanti altına alır.
    # -F: Cihazı belirtir.
    # raw: Özel karakter işlemeyi devre dışı bırakır.
    # -echo: Gönderilen karakterlerin geri yankılanmasını engeller.
    # 115200: Baud rate.
    stty -F $SERIAL_PORT raw -echo 115200
    
    # echo komutu ile seri porta motorları durdurma komutunu basarız.
    # -ne: Escape karakterlerini (\n) yorumla ve sonda yeni satır ekleme.
    # \r\n: Birçok seri cihaz için standart satır sonu.
    # Bu komut, ESP32'nin beklemediği bir formatta olsa bile, watchdog'un
    # devreye girmesi için zaman kazandırır ve normal veri akışını bozar.
    # Daha güvenilir yöntem, ESP32'nin anladığı formattır.
    # Önceki tasarımımıza göre format: <1000,1000,1000,1000>\n
    
    COMMAND="<1000,1000,1000,1000>\n"
    
    if [ -e "$SERIAL_PORT" ]; then
        echo -ne "$COMMAND" > "$SERIAL_PORT"
        echo "    -> Başarılı: '$COMMAND' komutu $SERIAL_PORT portuna gönderildi."
    else
        echo "    -> HATA: Seri port $SERIAL_PORT bulunamadı! Motorlar manuel olarak durdurulmalı!"
    fi
}

# --- Ana Betik Akışı ---

echo "==============================================="
echo "      !!! ACİL DURUM DURDURMA TETİKLENDİ !!!"
echo "==============================================="

kill_remote_nodes
kill_local_brain
send_serial_kill_signal

echo ""
echo "Tüm sistem bileşenlerine durdurma sinyali gönderildi."
echo "Fiziksel olarak gücü kesmeden önce durumu kontrol edin."
echo "==============================================="

# Betiğin çalıştırılabilir olduğundan emin olmak için:
# chmod +x scripts/emergency_kill.sh
#
# Çalıştırmak için:
# ./scripts/emergency_kill.sh
# veya seri port erişimi için gerekirse:
# sudo ./scripts/emergency_kill.sh