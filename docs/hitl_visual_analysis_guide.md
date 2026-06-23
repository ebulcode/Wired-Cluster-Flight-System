# Teknik Doküman: HITL Kurulumu Görsel Analiz ve Doğrulama Rehberi

Bu belge, "Wired-Cluster-Flight-System" projesinin Hardware-in-the-Loop (HITL) test aşamasındaki mekatronik kurulumun derinlemesine teknik analizini ve bu kurulumla gerçekleştirilen siber-fiziksel doğrulama prosedürlerinin ardındaki mühendislik mantığını açıklamaktadır.

---

### 1. Mekanik İzolasyon ve Rezonans Sönümleme (Vibration Dampening)

Atalet Ölçüm Birimleri (IMU), doğaları gereği ivme ve açısal hız ölçen son derece hassas MEMS (Mikro-Elektro-Mekanik Sistemler) sensörleridir. Karbon fiber bir şase, ne kadar rijit olursa olsun, yüksek devirli fırçasız motorların yarattığı yüksek frekanslı titreşimler için bir rezonans odası görevi görür.

**Problem (Aliasing):** Eğer IMU sensörünü barındıran S6 anakartı, şaseye doğrudan metal vidalarla sabitlenirse, bu mikro-titreşimler doğrudan sensörün algılama diyagramına iletilir. Sensör, aracın gerçek hareketini (düşük frekanslı, <50Hz) ayırt edemez ve motor titreşimlerini (yüksek frekanslı, >200Hz) de bir hareket olarak algılamaya başlar. Bu durum, Nyquist teoreminin bir sonucu olan "Aliasing" (Sensör Yanılsaması) yaratır. PID kontrolcüsü, bu sahte verilere dayanarak anlık, minik ve hatalı düzeltmeler yapmaya çalışır, bu da motorlarda "jello" etkisi olarak bilinen kararsızlığa ve aşırı ısınmaya yol açar.

**Çözüm (Mekanik Alçak Geçiren Filtre):** Görseldeki **poliüretan anti-titreşim takozları**, basit bir vida değil, birer mekanik alçak geçiren filtredir. Bu elastomerik malzeme, yüksek frekanslı titreşimlerin enerjisini absorbe ederek (ısıya dönüştürerek) sönümler. Bu sayede, IMU'ya sadece aracın gerçek ve yavaş hareketlerinden kaynaklanan düşük frekanslı ivmeler ulaşır. Bu, yazılımsal filtrelemeden (örn. Kalman Filtresi) çok daha önce, problemin fiziksel kaynağında çözülmesini sağlayan en etkin ve en temel yöntemdir.

### 2. Termal Tolerans ve Sürekli Performans (Thermal Management)

Dağıtık işlem kümemizdeki her bir anakart, aslında kendi başına güçlü birer bilgisayardır. Bu dört SoC (System-on-a-Chip), aralıksız olarak veri işler: Biri IMU verisi akıtır, diğeri kamera görüntüsünden konum hesaplar, üçüncüsü veriyi kriptolayıp 4.5G ile gönderir, dördüncüsü ise tüm bunları birleştirip PID döngüsünü çalıştırır.

**Problem (Thermal Throttling):** Bu sürekli ve yoğun işlem yükü, özellikle RNDIS (Remote Network Driver Interface Specification) protokolü üzerinden yapılan sürekli ağ iletişimi, işlemciler üzerinde ciddi bir termal yük oluşturur. Orijinal kasaları olmadan, çıplak işlemciler bu ısıyı verimli bir şekilde dağıtamaz. Isı belirli bir eşiği (genellikle 85-95°C) aştığında, işlemci kendini korumak için saat hızını (clock speed) düşürür. Bu olaya "Thermal Throttling" denir. Uçuş kontrolcüsü için bu, anlık gecikme (latency spike), hesaplama hatası veya tam bir donma anlamına gelebilir ki bu da tam bir felakettir.

**Çözüm (Pasif Soğutma):** Görseldeki her bir SoC'nin üzerine termal macun ile yapıştırılmış **alüminyum mini soğutucular (heatsinks)**, bu soruna karşı ilk savunma hattıdır. Soğutucular, işlemcinin küçük yüzey alanındaki ısıyı, kanatçıklı yapıları sayesinde çok daha geniş bir yüzey alanına yayarak havayla temasını artırır ve konveksiyon yoluyla ısının daha verimli bir şekilde dağıtılmasını sağlar. Bu pasif soğutma, sistemin nominal çalışma koşullarında termal eşiğin altında kalmasını garanti altına almayı hedefler.

### 3. Siber-Fiziksel Doğrulama (Osiloskop Test Prosedürü)

Uçuş sistemlerinde güvenlik, bir opsiyon değil, bir zorunluluktur. Donanım döngüde test aşamasında pervanelerin sökülmesi, bir tavsiye değil, değiştirilemez bir **havacılık kuralıdır.** Amaç, kontrol edilemeyen bir kinetik enerjinin (dönen pervane) test ortamından tamamen izole edilmesidir.

**Problem (Yazılım ve Fiziksel Dünya Arasındaki Gecikme):** `main_brain.py` içindeki PID döngüsünün bir motor hızını artırma kararı vermesi ile o motorun ESC'sinin bu karara karşılık gelen PWM sinyalini alması arasında geçen süre, "sistem gecikmesi" veya "end-to-end latency" olarak bilinir. Bu gecikme; Python kodunun işlenme süresi, işletim sistemi zamanlayıcısı (scheduler), USB/UART veri yolu gecikmesi ve ESP32'nin kendi işlem süresinin toplamıdır. Eğer bu gecikme çok yüksekse, PID kontrolcüsü, aracın çoktan geçmiş bir durumuna tepki vermeye çalışır ve bu da kontrolsüz salınımlara (P-gain oscillations) yol açar.

**Çözüm (Osiloskop ile Gecikme Ölçümü):** Masadaki osiloskop, bu siber-fiziksel gecikmeyi nanosaniye hassasiyetinde ölçmek için kullanılır.
1.  **Tetikleme (Trigger):** Test betiği, PID döngüsüne ani bir step-input (basamak girdisi) uygular (örn. roll komutunu aniden -10'dan +10'a çeker). Bu komutun işletim sistemine verildiği an, bir GPIO pini üzerinden osiloskopa tetikleme sinyali (Kanal 1) olarak gönderilir.
2.  **Ölçüm (Measurement):** Osiloskopun ikinci kanalı (Kanal 2), bu komuttan etkilenmesi beklenen motorun (örneğin ön sağ motor) PWM sinyal çıkışına bağlanır.
3.  **Analiz:** Osiloskop ekranında, Kanal 1'deki tetikleme sinyalinin yükselen kenarı ile Kanal 2'deki PWM sinyalinin değişmeye başladığı an arasındaki zaman farkı (`Δt`) ölçülür. Bu değer, bizim sistemimizin toplam siber-fiziksel gecikmesidir.
4.  **Karar:** Ölçülen bu gecikme (örneğin 5ms), PID döngüsünün çalışabileceği maksimum frekansı (1/0.005s = 200Hz) ve sistemin ne kadar "tepkisel" (responsive) olduğunu belirleyen en temel verilerden biridir. Bu değerin kararlı ve düşük olması, sistemin güvenilirliğinin bir kanıtıdır.
