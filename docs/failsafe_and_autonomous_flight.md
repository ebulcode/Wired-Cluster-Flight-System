# Teknik Manifesto: Otonom Uçuş ve Failsafe Felsefesi

Bu doküman, "Wired-Cluster-Flight-System" projesinin temel felsefesini ve "RTOS (Gerçek Zamanlı İşletim Sistemi) olmadan güvenilir bir uçuş kontrolcüsü yapılamaz" şeklindeki geleneksel görüşe karşı sunduğu teknik argümanları ortaya koyan bir manifestodur. Projemiz, modern donanımların ve dağıtık mimarinin akıllıca kullanımıyla, standart Linux araçlarının bile nasıl gerçek zamanlıya yakın (near real-time) performans ve sarsılmaz bir güvenlik sunabileceğinin canlı bir kanıtıdır.

---

### 1. GPS-Denied Navigasyon: Yeryüzünü Uyduya Dönüştürmek

Modern havacılık, on yıllardır GPS'e bağımlıdır. Ancak bu bağımlılık, sinyal kaybı (tüneller, kentsel kanyonlar) veya sinyal karıştırma (jamming) gibi durumlarda bir Aşil topuğuna dönüşür. Bizim yaklaşımımız, bu harici bağımlılığı reddederek, aracın kendi çevresini bir referans noktasına dönüştürmesidir.

**Metodoloji (Visual Odometry):** A9 anakartı üzerinde çalışan Vision Node'umuz, bu felsefenin merkezindedir. Süreç şu şekilde işler:
1.  **Özellik Tespiti (Feature Detection):** OpenCV kütüphanesi kullanılarak, kamera tarafından görülen zemindeki beton çatlakları, çimen dokusu veya asfalt desenleri gibi benzersiz görsel "parmak izleri" (features) tespit edilir (örn. ORB veya SIFT algoritmalarıyla).
2.  **Optik Akış (Optical Flow):** Araç hareket ettiğinde, bu tespit edilen özelliklerin kamera çerçevesi içindeki hareketi takip edilir. Bu akış vektörleri, aracın hangi yönde ve ne kadar hızla yer değiştirdiğinin bir ölçümüdür.
3.  **Pozisyon Tahmini (Pose Estimation):** Ardışık görüntüler arasındaki bu özellik akışını analiz eden matematiksel modeller (örn. RANSAC ile Essential Matrix ayrıştırması), aracın 3D uzaydaki 6 serbestlik dereceli (6-DoF) hareketini (x, y, z pozisyonu ve roll, pitch, yaw rotasyonu) yüksek bir hassasiyetle hesaplar.

Sonuç olarak sistem, pahalı ve harici sinyallere bağımlı olmak yerine, **altındaki yeryüzünü bir uydu gibi kullanarak** kendi pozisyonunu santimetre hassasiyetinde bilir. Bu, gerçek otonominin en saf halidir.

### 2. Siber-Fiziksel Sigorta: ESP32 Watchdog Zamanlayıcısı

"Standart bir Linux çekirdeği, gerçek zamanlı garantiler sunmaz." Bu doğru bir ifadedir, ancak eksiktir. Problem, gecikme (latency) olasılığı değil, bu gecikmenin **kontrolsüz bir felakete** yol açmasını engellemektir.

**Problem Senaryoları:**
-   `main_brain.py` betiğini çalıştıran Debian işletim sistemi, anlık bir I/O (girdi/çıktı) işlemi nedeniyle 100 milisaniye gecikebilir.
-   Master Node (Redmi) ile ESP32 arasındaki USB kablosu, bir sarsıntı anında temassızlık yapabilir.
-   `main_brain.py` betiği, beklenmedik bir Python hatası nedeniyle çökebilir.

**Çözüm (Donanımsal Güven):** Bu senaryoların hiçbiri, uçuşun kontrolsüz bir şekilde sona ermesi için bir mazeret olamaz. ESP32'nin içine gömülü olan **Watchdog Timer (Bekçi Köpeği Zamanlayıcısı)**, bizim siber-fiziksel sigortamızdır. Bu bir yazılım değil, basit ve sarsılmaz bir donanım sayacıdır.
-   **İşleyiş:** `main_brain.py`'den gelen her geçerli seri komut (`<1500,1510,...>`), ESP32'deki bu sayacı sıfırlar. Bu, "Her şey yolunda, ben hayattayım" mesajıdır.
-   **Tetiklenme:** Eğer 1 saniye (veya tanımlanan herhangi bir süre) boyunca bu "kalp atışı" sinyali gelmezse, sayaç sıfırlanamaz ve taşar (overflow).
-   **Eylem:** Sayaç taştığında, ESP32'nin ana döngüsü veya bir donanım kesmesi (interrupt), yazılımın durumundan tamamen bağımsız olarak, motor kontrol pinlerine bağlı tüm PWM kanallarını **sorgusuz sualsiz 1000µs (rölanti/durdurma) seviyesine çeker.**

Bu mekanizma, Master Beyin'in donması, kablonun kopması veya yazılımın çökmesi durumunda aracın gökyüzünden bir taş gibi düşmesini değil, motorları rölantiye alarak kontrollü bir alçalmaya başlamasını veya en azından taklalar atarak bir "flyaway" yaşamasını engeller. Bu, deterministik olmayan bir sisteme deterministik bir güvenlik katmanı eklemektir.

### 3. Dağıtık Zekanın Zaferi: Atıktan Sanata Mühendislik

Projemizin nihai başarısı, sadece teknik bir başarı değil, aynı zamanda bir mühendislik etiği manifestosudur. Çekmecelerde unutulmuş, elektronik atık (e-waste) olmaya aday on-yıllık telefon anakartlarını alıp, onları modern, yedekli ve güvenli bir uçuş kontrolcüsüne dönüştürmek, günümüzün "tüket ve at" kültürüne bir başkaldırıdır.

-   **Yenilikçi "Hack":** Ekran, batarya, kasa gibi tüm gereksiz bileşenlerden arındırılan çıplak işlem gücü, basit bir USB Hub ve Linux'un temel RNDIS ağ protokolü ile birbirine bağlanmıştır. Bu, pahalı, kapalı kaynaklı uçuş kontrol donanımlarına karşı, son derece ucuz, modüler ve şeffaf bir alternatif sunar.
-   **Dağıtık Güç:** Tek bir merkezi işlemcinin her şeyi yapmaya çalıştığı monolitik sistemlerin aksine, bizim mimarimiz her görevi bir uzmana devreder. Vision Node sadece görür, IMU Node sadece hisseder, Blackbox Node sadece kaydeder ve Master Brain sadece düşünür. Bu görev ayrılığı, sistemin genel kararlılığını ve performansını artırır.
-   **Sonuç:** Bu proje, eldeki kaynakları akıllıca kullanarak, siber güvenlik (kriptolu loglama), modern navigasyon (Visual Odometry) ve katmanlı güvenlik (yazılımsal ve donanımsal Failsafe) gibi en karmaşık konseptlerin bile, açık kaynak felsefesi ve saf mühendislik yaratıcılığı ile hayata geçirilebileceğinin kanıtıdır. Bu, atıktan sanata bir dönüşüm hikayesidir.
