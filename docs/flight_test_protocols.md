# Faz 2: Uçuş Test Protokolleri ve Prosedürleri

Bu doküman, "Wired-Cluster-Flight-System" projesinin saha testleri sırasında uygulanacak olan standart operasyon prosedürlerini (SOP) içerir. Her bir test, bir öncekini başarıyla tamamlamadan başlatılamaz. Amaç, maksimum güvenlik altında sistematik veri toplamak ve sistemin kararlılığını doğrulamaktır.

## Aşama 1: HITL (Hardware-in-the-Loop) - Masaüstü Sistem Doğrulaması

**Durum:** Pervaneler **SÖKÜLÜ**. Araç, test masasına sabitlenmiş. Güç, akım limitli bir laboratuvar güç kaynağından sağlanmalı veya tam dolu bir batarya ile yapılmalıdır.

**Amaç:** Uçuşun elektriksel ve yazılımsal simülasyonunu yaparak, ana bileşenlerin entegrasyonunu ve Failsafe sistemlerinin çalıştığını doğrulamak.

### Protokol 1.1: PWM Sinyal Doğrulaması
1.  **Ekipman:** 2 kanallı bir osiloskop.
2.  **Bağlantı:** Osiloskop probunun toprak klipsi, ESP32'nin ortak toprağına (Common Ground) bağlanır. Probun ucu, sırasıyla Motor 1'den Motor 4'e kadar olan PWM sinyal çıkış pinlerine dokundurulur.
3.  **Test:** `deploy_and_start.sh` betiği çalıştırılır. Sistemin rölantide (idle) çalışması beklenir.
4.  **Beklenen Sonuç:** Osiloskop ekranında yaklaşık 1000µs (mikrosaniye) genişliğinde, stabil bir kare dalga (PWM sinyali) gözlemlenmelidir. Sisteme elle (manuel modda) gaz verildiğinde, bu sinyalin genişliğinin (pulse width) 2000µs'ye doğru orantılı bir şekilde arttığı doğrulanmalıdır. Bu test, `main_brain` -> `ESP32` -> `ESC` sinyal zincirinin çalıştığını teyit eder.

### Protokol 1.2: Failsafe Mekanizması Testi
1.  **Senaryo A: Yazılımsal Failsafe (Master Beyin)**
    - Sistem normal çalışırken, IMU Düğümü'nün (Samsung S6) güç veya ağ bağlantısı aniden kesilir.
    - **Beklenen Sonuç:** `main_brain.py` terminalinde "UYARI: ... IMU verisi alınamadı! Failsafe aktif!" mesajı belirmelidir. Osiloskopta, tüm motor kanallarındaki PWM sinyalinin anında 1000µs'ye (rölanti) düştüğü gözlemlenmelidir.
2.  **Senaryo B: Donanımsal Failsafe (ESP32 Watchdog)**
    - Sistem normal çalışırken, `main_brain` ile ESP32 arasındaki UART (USB) kablosu fiziksel olarak çekilir.
    - **Beklenen Sonuç:** 1 saniye (config dosyasında ve ESP32 kodunda tanımlanan süre) içinde, ESP32'nin donanımsal Watchdog zamanlayıcısı devreye girmelidir. Osiloskopta, tüm motor kanallarındaki PWM sinyalinin, `main_brain`'den bağımsız olarak, doğrudan ESP32 tarafından 1000µs'ye çekildiği doğrulanmalıdır. Bu, en katastrofik senaryoda bile sistemin kontrolü kaybettiğini anlayıp motorları durdurduğunu kanıtlar.

## Aşama 2: Tethered Flight (Bağlı Uçuş) - PID Ayarlaması

**Durum:** Pervaneler **TAKILI**. Araç, 4 köşesinden yere veya sabit ağırlıklara sağlam iplerle bağlanmış. İpler, aracın yerden 30-50 cm'den fazla yükselmesine izin vermeyecek kadar kısa ve gergin olmalıdır. Test alanı, insanlardan ve engellerden arındırılmış olmalıdır.

**Amaç:** Gerçek dünya koşullarında (aerodinamik ve titreşim etkileri altında) PID kontrol döngüsünün ince ayarını (tuning) yapmak.

### Protokol 2.1: PID İnce Ayar Metodolojisi (Ziegler-Nichols Metodu Adaptasyonu)
1.  **Başlangıç:** `config.py` dosyasında, `PID_KI` ve `PID_KD` katsayıları sıfıra (`0.0`) ayarlanır. Sadece `PID_KP` (Oransal) ile başlanır.
2.  **P Kazancını Artırma:** Araca yavaşça kalkış yapması için gaz verilir. `PID_KP` değeri, araçta küçük salınımlar (oscillations) başlayana kadar yavaş yavaş artırılır. Bu salınımların başladığı `Kp` değeri "Kritik Kazanç (Ku)" olarak not edilir. Salınım periyodu (Tu) da ölçülür.
3.  **Rezonans Sönümleme (D Kazancı):** `PID_KD` (Türevsel) kazancı yavaş yavaş artırılır. D kazancı, bir sönümleyici (damper) gibi davranarak P'nin neden olduğu salınımları yumuşatır ve aracın daha keskin tepki vermesini sağlar. Amaç, salınımlar tamamen durana kadar D'yi artırmaktır. Aşırı D değeri, sisteme yüksek frekanslı gürültü ve titreşim ekleyebilir, bu nedenle dikkatli olunmalıdır.
4.  **Sabit Durum Hatasını Düzeltme (I Kazancı):** Araç havada asılıyken (hover), hafif bir sürüklenme veya irtifa kaybı yaşanabilir. `PID_KI` (İntegral) kazancı, bu tür uzun vadeli hataları sıfırlamak için yavaşça artırılır. I kazancı, geçmişteki hataların birikimini hesaba katar. Aşırı I değeri, "integral wind-up" denen ve sistemin tepkisini yavaşlatan bir duruma yol açabilir.
5.  **İterasyon:** Bu P-D-I ayarlama süreci, araç bağlıyken stabil, tepkisel ve salınımsız bir hover durumuna ulaşana kadar tekrarlanır.

## Aşama 3: Free Flight (Serbest Uçuş) - Görev Doğrulaması

**Durum:** Pervaneler **TAKILI**. Araç serbest. Geniş, açık ve güvenli bir uçuş alanı. Yer istasyonu ve acil durum mekanizmaları hazır.

**Amaç:** GPS olmadan, sadece Visual Odometry ve IMU füzyonu ile aracın kararlı bir şekilde uçabildiğini, pozisyonunu koruyabildiğini ve komutlara yanıt verebildiğini doğrulamak.

### Protokol 3.1: Kalkış Öncesi Kontrol Listesi (Pre-flight Checklist)
- [ ] **Batarya:** Uçuş bataryası tam dolu (4S için 16.8V, 6S için 25.2V). Voltaj ölçer ile doğrulandı.
- [ ] **Mekanik:** Tüm vidalar sıkı. Pervanelerde çatlak/hasar yok. Pervaneler doğru yönde (CW/CCW) ve sıkıca takılı.
- [ ] **Yazılım:** `deploy_and_start.sh` başarıyla çalıştırıldı. Tüm düğümlerin (IMU, Vision, Blackbox) terminalde "başlatıldı" mesajı verdiği doğrulandı. `main_brain` logları akıyor.
- [ ] **Sensör Verisi:** `main_brain` loglarında, IMU'dan gelen `roll` ve `pitch` değerlerinin 0'a yakın olduğu (düz zeminde) ve Vision'dan pozisyon verisinin geldiği doğrulandı.
- [ ] **Failsafe Kontrolü:** Uzaktan kumanda (varsa) veya yer istasyonu ile Failsafe manuel olarak tetiklendi ve motorların durduğu doğrulandı.
- [ ] **Acil Durum Betiği:** `emergency_kill.sh` betiğinin hazır ve çalıştırılabilir olduğu doğrulandı.
- [ ] **Uçuş Alanı:** Alan temiz, insanlar ve hayvanlar güvenli mesafede. Hava durumu uçuşa elverişli.

### Protokol 3.2: İlk Serbest Kalkış
1.  Araç, yerden 1-2 metre yüksekliğe yavaşça kaldırılır ve hover (havada asılı kalma) durumuna getirilir.
2.  Visual Odometry sisteminin, aracın pozisyonunu ne kadar başarılı bir şekilde koruduğu gözlemlenir. Küçük sürüklenmeler normaldir.
3.  Çok yavaş ve yumuşak stick komutları ile aracın Roll, Pitch ve Yaw eksenlerindeki tepkileri test edilir.
4.  Uçuş, 1-2 dakikayı geçmeyecek şekilde kısa tutulur.
5.  Araç güvenli bir şekilde indirilir.
6.  `cloud_crypto_logger.py` tarafından buluta gönderilen şifreli loglar ve `main_brain` logları, uçuş sonrası analiz için yedeklenir.
