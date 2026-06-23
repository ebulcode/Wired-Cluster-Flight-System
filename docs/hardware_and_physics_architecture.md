# Donanım Mimarisi ve Fiziksel Optimizasyonlar

Bu doküman, "Wired-Cluster-Flight-System" projesinde kullanılan çıplak anakartların (uzay montaj) drone şasesi üzerinde stabil, güvenli ve performanslı bir şekilde çalışmasını sağlamak için uygulanan kritik donanım ve fiziksel mühendislik çözümlerini detaylandırmaktadır.

## 1. Titreşim Sönümleme (IMU Aliasing Önleme)

**Problem:** Yüksek devirli motorların ve pervanelerin oluşturduğu titreşimler, doğrudan şaseye monte edilen hassas Atalet Ölçüm Birimi (IMU - Inertial Measurement Unit) sensörlerinde "aliasing" adı verilen yanıltıcı veri üretimine neden olur. Bu durum, PID kontrolcüsünün yanlış kararlar almasına ve uçuşun istikrarsızlaşmasına (jello effect) yol açar.

**Çözüm:** IMU sensörünü barındıran Samsung S6 anakartı, şaseye doğrudan vidalanmak yerine, titreşim emici bir ara katman üzerinden monte edilmiştir. Bu amaçla, PCB'nin dört köşesine özel olarak tasarlanmış **poliüretan veya silikon bazlı anti-titreşim takozları** yerleştirilmiştir. Bu takozlar, yüksek frekanslı titreşimleri sönümleyerek IMU'nun temiz ve doğru veri üretmesini garanti altına alır. Bu, yazılımsal filtrelemeye ek olarak, sorunu fiziksel katmanda çözen en etkili yöntemdir.

![Vibration Damping](https'://i.imgur.com/bA6B6c5.png')
*Fig. 1: Anakartın anti-titreşim takozları ile şaseye montajı.*

## 2. Termal Yönetim (Thermal Throttling Kontrolü)

**Problem:** Orijinal kasalarından ve soğutma çözümlerinden ayrılan güçlü işlemcilere (SoC - System on a Chip) sahip anakartlar (özellikle Redmi ve A9), yüksek işlem yükü altında hızla ısınır. Bu durum, işlemcinin kendini korumak için performansını düşürmesine, yani "Thermal Throttling"e girmesine neden olur. Bu, uçuş sırasında anlık komut gecikmelerine veya kontrol kaybına yol açabilecek kabul edilemez bir risktir.

**Çözüm:** Her bir çıplak işlemcinin (SoC) üzerine, termal macun ile birlikte **alüminyum bir soğutucu (heatsink)** yapıştırılmıştır. Buna ek olarak, işlem kümesinin üzerine konumlandırılan 5V ile çalışan **yüksek devirli bir fırçasız fan (brushless fan)**, sürekli hava akışı sağlayarak oluşan ısıyı aktif olarak dağıtır. Bu aktif soğutma sistemi, en yoğun hesaplama anlarında bile işlemcilerin en üst performansta stabil bir şekilde çalışmasını sağlar.

## 3. Batarya ve Güç Optimizasyonu

**Problem:** 4 adet yüksek performanslı anakartın her birini ayrı ayrı güç kaynaklarıyla beslemek, ağırlığı, karmaşıklığı ve potansiyel hata noktalarını artırır. Ayrıca, telefon bataryalarının anlık akım çekme (discharge rate) kapasiteleri, uçuş manevraları sırasındaki ani güç taleplerini karşılamak için yetersiz kalabilir.

**Çözüm:** Sistemin tüm düşük voltajlı bileşenleri (4 anakart ve ESP32), ana uçuş bataryasına (LiPo) bağlı tek bir merkezi **UBEC (Universal Battery Elimination Circuit) güç dağıtım paneli** üzerinden beslenir. Bu panel, yüksek voltajlı LiPo bataryasından aldığı gücü, tüm anakartlar için kayıpsız ve kararlı bir **5V** seviyesine regüle eder. Bu yaklaşım:
- Ağırlığı ve kablo karmaşasını azaltır.
- Tek bir noktadan güç yönetimi sağlayarak verimliliği artırır.
- Tüm sistem için stabil ve gürültüsüz bir güç hattı oluşturarak elektronik kararlılığı en üst düzeye çıkarır.
