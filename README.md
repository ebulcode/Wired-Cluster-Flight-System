# Wired-Cluster-Flight-System: Atıl Donanımdan Doğan Uçuş Kontrolcüsü

Bu proje, "Gereksiz icat çıkarma" diyenlere inat, günlük hayatta "çöp" olarak nitelendirilebilecek eski ve atıl Android telefonların, batarya ve ekranlarından arındırılarak nasıl yüksek performanslı, modüler bir Uçuş Kontrol Sistemi'ne (Flight Control System) dönüştürülebileceğini kanıtlamak amacıyla doğmuştur. Sistem, çıplak anakartların "uzay montaj" (space frame) tekniğiyle bir araya getirildiği ve her birinin özel bir göreve adandığı dağıtık bir mimari üzerine kuruludur.

Tüm düğümler (node), gerçek zamanlı operasyonlar için optimize edilmiş ve gereksiz servislerden arındırılmış özel bir **Debian** dağıtımı ile çalışmaktadır. Bu sayede, Android'in getirdiği gecikme (latency) ve kaynak tüketimi sorunları bertaraf edilmiştir.

## Sistem Mimarisi ve Veri Akışı

Aşağıdaki şema, kümelenmiş (clustered) donanım topolojisini, her bir düğümde çalışan ana betiği ve düğümler arası veri akışını göstermektedir.

```mermaid
graph TD
    subgraph "Drone Şasesi"
        direction LR
        
        subgraph "İşlem Kümesi (Compute Cluster)"
            direction TB
            Master_Redmi("Redmi (Master Brain)<br><b>main_brain.py</b><br>PID & Failsafe Logic");
            IMU_S6("Samsung S6 (IMU Node)<br>sensor_stream.py<br>6-Eksen IMU Verisi");
            Vision_A9("Samsung A9 (Vision Node)<br>visual_odometry.py<br>Görüntü Tabanlı Konumlandırma");
            Blackbox_ETab("E-Tab 5 (Blackbox Node)<br>cloud_crypto_logger.py<br>AES-256 Kriptolu Loglama");
        end

        subgraph "Aktüatör ve Güç"
            direction TB
            ESP32("ESP32 (Watchdog Bridge)<br>esp32_watchdog_bridge.ino<br>PWM Köprüsü & Donanımsal Failsafe");
            Power("UBEC Güç Dağıtımı<br>5V Stabilize Güç");
            ESCs("Motor Sürücüleri (ESC)");
        end

        IMU_S6 -- "IMU Verisi (UDP)" --> Master_Redmi;
        Vision_A9 -- "Konum Verisi (UDP)" --> Master_Redmi;
        Master_Redmi -- "PWM Komutları (UART)" --> ESP32;
        ESP32 -- "PWM Sinyali" --> ESCs;
        
        Power --> IMU_S6;
        Power --> Vision_A9;
        Power --> Blackbox_ETab;
        Power --> Master_Redmi;
        Power --> ESP32;
    end

    subgraph "Dış Dünya"
        Cloud("Bulut Sunucu<br>Uzak Telemetri Depolama");
        GCS("Yer Kontrol İstasyonu (GCS)<br>Ardupilot Vizyonu");
    end

    Blackbox_ETab -- "Kriptolu Telemetri (4.5G/5G)" --> Cloud;
    Master_Redmi -.-> GCS;

    style Master_Redmi fill:#b71c1c,stroke:#333,stroke-width:2px,color:#fff
    style Vision_A9 fill:#0d47a1,stroke:#333,stroke-width:2px,color:#fff
    style IMU_S6 fill:#0d47a1,stroke:#333,stroke-width:2px,color:#fff
    style Blackbox_ETab fill:#4a148c,stroke:#333,stroke-width:2px,color:#fff
    style ESP32 fill:#004d40,stroke:#333,stroke-width:2px,color:#fff
    style Cloud fill:#f57f17,stroke:#333,stroke-width:2px,color:#fff
```

## Aşama 2: Mekatronik Entegrasyon ve HITL Test Kurulumu

![HITL Test Kurulumu](assets/images/hitl_integration.png)

*F450 karbon fiber şase üzerinde, çıplak telefon anakartlarının (uzay montaj) poliüretan takozlarla merkeze sabitlendiği donanım döngüde (Hardware-in-the-Loop) test aşaması. Güvenlik protokolü gereği pervaneler sökülmüş olup, ESP32 ve ESC arasındaki PWM sinyalleri osiloskop ile doğrulanmaktadır.*

## Aşama 3: Uçuş Testi, Görsel Odometri ve Ölü Adam Anahtarı (İspat Anı)

![Failsafe Hover Test](assets/images/failsafe_hover.png)

*GPS-Denied (GPS'siz) ortamda A9 Visual Odometry düğümü ile 1 metre irtifada stabil asılı kalma (hover) testi. Görselin can alıcı noktası: Master node (Redmi) kablosu kasıtlı olarak sökülmüş olmasına rağmen ESP32 Watchdog Timer devreye girmiş ve Flyaway (kontrolsüz uçuş) engellenerek siber-fiziksel güvenlik kanıtlanmıştır.*

## Beyin-ESP32 İletişim Protokolü

Sistemin en kritik anlarından biri, merkezi beynin (Python) hesapladığı motor komutlarını, gerçek zamanlı olarak motorları süren ESP32'ye (C++) iletmesidir. Bu işlem "makine dili çevirisi" değil, standart bir **seri (UART) veri iletişim protokolüdür.**

1.  **Verinin Hazırlanması:** `main_brain.py`, 4 motor için hesapladığı PWM değerlerini (örneğin: 1500, 1510, 1490, 1505) alır.
2.  **Formatlama:** Bu sayıları, başlangıç (`<`), bitiş (`>`) ve ayraç (`,`) karakterleriyle birlikte basit bir metin (string) haline getirir.
    ```
    "<1500,1510,1490,1505>\n"
    ```
    `\n` (newline) karakteri, komutun bittiğini belirtir.
3.  **Gönderim:** Bu metin, `/dev/ttyUSB0` gibi bir seri port üzerinden ESP32'ye byte dizisi olarak gönderilir.
4.  **Alım ve Ayrıştırma:** ESP32'de çalışan `esp32_watchdog_bridge.ino` kodu, seri portu sürekli dinler. `<` ile başlayan ve `>` ile biten bir komut aldığında, içindeki metni ayraçlardan bölerek 4 ayrı PWM değerini elde eder.
5.  **Uygulama:** Elde edilen bu tamsayı (integer) değerler, ESP32'nin `servo.writeMicroseconds()` fonksiyonu aracılığıyla motor sürücülerinin anladığı gerçek PWM sinyallerine dönüştürülür.

Bu basit ama etkili protokol, farklı dillerde (Python ve C++) yazılmış iki işlemcinin güvenilir bir şekilde haberleşmesini sağlar.

## Kurulum ve Çalıştırma

Bu projeyi kendi sisteminizde kurmak ve çalıştırmak için aşağıdaki adımları izleyin.

### 1. Ön Gereksinimler
- Her bir telefon anakartına Debian tabanlı, minimum bir Linux dağıtımının kurulmuş olması.
- Fiziksel bağlantıların `docs/hardware_and_physics_architecture.md` belgesine uygun olarak yapılması.
- ESP32'ye `esp32_firmware/esp32_watchdog_bridge.ino` kodunun Arduino IDE veya PlatformIO üzerinden yüklenmiş olması.

### 2. Projeyi Klonlama
```bash
git clone https://github.com/KULLANICI_ADINIZ/Wired-Cluster-FS.git
cd Wired-Cluster-FS
```

### 3. Python Ortamını Hazırlama
Tüm Python betiklerinin çalışacağı her bir Linux düğümünde (Redmi, S6, A9, E-Tab) bu adımları tekrarlayın.

```bash
# Python3 ve venv'in kurulu olduğundan emin olun
# sudo apt update && sudo apt install python3-venv

# Sanal bir Python ortamı oluşturun
python3 -m venv venv

# Sanal ortamı aktif hale getirin
source venv/bin/activate

# Gerekli kütüphaneleri yükleyin
pip install -r requirements.txt
```

### 4. Yapılandırma
Projenin çalışması için ağ ayarlarının doğru yapılması kritik öneme sahiptir.
1. Ana dizindeki `config.py` dosyasını bir metin editörü ile açın.
2. `MASTER_BRAIN_IP` değişkenini, Redmi cihazınızın alacağı IP adresi ile güncelleyin.
3. Gerekirse diğer port ve seri port ayarlarını kontrol edin.

### 5. Betikleri Çalıştırma
Her bir betiği, ilgili olduğu cihazda, sanal ortam aktifken çalıştırın:

- **Samsung S6 (IMU Node) üzerinde:**
  ```bash
  python nodes/imu_node_s6/sensor_stream.py
  ```

- **Samsung A9 (Vision Node) üzerinde:**
  ```bash
  python nodes/vision_node_a9/visual_odometry.py
  ```

- **E-Tab 5 (Blackbox Node) üzerinde:**
  ```bash
  python nodes/blackbox_node_etab/cloud_crypto_logger.py
  ```

- **Redmi Note 12 Pro (Master Brain) üzerinde:**
  ```bash
  python nodes/master_node_redmi/main_brain.py
  ```
Sistem bu komutlarla birlikte tam olarak aktif hale gelecektir. Master Brain, diğer düğümlerden veri almaya başlayacak ve ESP32'ye komutlar gönderecektir.

---
## Yazar & İletişim

Bu proje **ebulcode** mahlaslı mühendis tarafından tasarlanmış ve geliştirilmiştir.

- **Email:** [codealpx@gmail.com](mailto:codealpx@gmail.com)
- **LinkedIn:** [linkedin.com/in/ebulcode](https://linkedin.com/in/ebulcode)
- **X (Twitter):** [@ebulcode](https://twitter.com/ebulcode)
- **Instagram:** [@mutawiralp](https://instagram.com/mutawiralp)