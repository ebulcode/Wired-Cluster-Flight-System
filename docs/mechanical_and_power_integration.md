# Faz 2: Mekanik ve Güç Entegrasyon Dokümanı

## 1. Şase ve Mekanik Yerleşim

### 1.1. Şase Seçimi ve Montajı
Projenin bu aşamasında, endüstri standardı haline gelmiş, yüksek mukavemet/ağırlık oranına sahip **F450 veya F550 quad/hexa-copter karbon fiber şaseler** kullanılacaktır. Karbon fiberin rijitliği, yüksek frekanslı titreşimleri minimize ederken, modüler yapısı bileşen yerleşimi için gerekli esnekliği sağlar. Tüm vidalar, uçuş sırasındaki titreşimle gevşememeleri için orta-sertlikte (mavi) vida sabitleyici (threadlocker) ile sıkılmalıdır.

### 1.2. Ağırlık Merkezi (Center of Gravity - CG) Optimizasyonu
Dağıtık işlem kümemizin (4 adet çıplak anakart) şase üzerindeki yerleşimi, aracın uçuş dinamikleri için hayati öneme sahiptir.
- **Milimetrik Yerleşim:** Tüm anakartlar (Redmi, S6, A9, E-Tab 5), ana güç dağıtım kartı (PDB) ve batarya, aracın Roll (Yunuslama) ve Pitch (Yatış) eksenlerinin kesişim noktası olan Ağırlık Merkezine (CG) mümkün olan en yakın ve simetrik konumda yerleştirilmelidir.
- **CG Tespiti:** Montaj sonrası şasenin X ve Y eksenlerinden parmakla dengelenerek CG noktası bulunur. Bataryanın konumu, bu dengeyi mükemmelleştirmek için son ayar (fine-tuning) olarak kullanılır. Hatalı CG, PID döngüsünün sürekli olarak bir ekseni düzeltmeye çalışmasına, bu da verimsiz uçuşa ve motorların aşırı ısınmasına neden olur.

### 1.3. IMU Düğümü İzolasyonu (S6)
**En Kritik Mekanik Adım:** Atalet Ölçüm Birimi (IMU) verisinin temizliği, uçuş kararlılığının temelidir.
- **Titreşim Sönümleme:** IMU düğümü olarak görev yapan Samsung S6 anakartı, şaseye ASLA doğrudan metal veya sert plastik vidalarla bağlanmamalıdır.
- **Poliüretan Takozlar:** S6 kartı, şase ile arasına yerleştirilecek olan **4 adet M3 poliüretan anti-titreşim takozu** üzerine monte edilmelidir. Bu takozlar, motorlardan gelen yüksek frekanslı titreşimleri absorbe ederek IMU sensörünün "aliasing"e girmesini engeller ve PID kontrolcüsüne temiz veri akışı sağlar.

## 2. Güç Mimarisi ve Topraklama

### 2.1. Yüksek Akım Hattı (Batarya -> ESC)
- Ana güç kaynağı olarak, yüksek deşarj oranına sahip (minimum 50C) bir **4S (14.8V) veya 6S (22.2V) Li-Po batarya** kullanılacaktır.
- Batarya, XT60 veya XT90 gibi yüksek akım konnektörleri aracılığıyla doğrudan Güç Dağıtım Kartı'na (PDB) bağlanır.
- PDB, bataryadan gelen bu yüksek akımı, 4 veya 6 adet Motor Sürücüsü'ne (ESC) dağıtır.

### 2.2. Düşük Voltaj Hattı (5V Regülasyonu)
- **UBEC Modülü:** Çıplak telefon anakartları ve diğer çevre birimleri (örn. USB Hub) 5V ile çalışır. PDB üzerindeki 14.8V/22.2V çıkışı, bu hassas elektronikler için ölümcüldür. Bu nedenle, PDB'den alınan yüksek voltaj, harici bir **5V/5A kapasiteli UBEC (Universal Battery Elimination Circuit)** modülüne girilir.
- **Güvenli Dağıtım:** UBEC, voltajı 5V'a düşürdükten sonra, bu regüle edilmiş ve "temiz" güç, özel yapım bir dağıtım kablosuyla 4 adet telefon anakartına ve varsa diğer 5V bileşenlere dağıtılır. Bu, tüm işlem kümesinin tek ve stabil bir kaynaktan beslenmesini sağlar.

### 2.3. KRİTİK UYARI: Ortak Toprak (Common Ground) Zorunluluğu

**BU ADIM ATLANIRSA SİSTEMİNİZİN ELEKTRONİK AKSAMI GERİ DÖNÜLEMEZ ŞEKİLDE YANACAKTIR!**

- **Problem:** ESP32 (ve dolayısıyla tüm işlem kümesi), UBEC üzerinden kendi 5V/GND hattına sahiptir. Motor Sürücüleri (ESC'ler) ise doğrudan bataryanın GND hattını kullanır. Bu iki sistem arasında bir "toprak referans" farkı oluşur.
- **Fiziksel Sonuç:** ESP32, ESC'ye bir PWM sinyali (veri) gönderdiğinde, ESC bu sinyalin voltaj seviyesini (HIGH/LOW) kendi toprak referansına göre yorumlamaya çalışır. Ortak bir referans noktası olmadığında, bu sinyal "havada kalır" (floating) ve ESC tarafından ya hiç anlaşılamaz ya da yanlış yorumlanır. En kötü durumda, farklı toprak potansiyelleri arasında oluşacak akım, ESP32'nin veya ESC'nin sinyal pinini yakar.
- **KESİN ÇÖZÜM:** Her bir ESC'nin 3 pinli sinyal kablosunda genellikle 3 renk bulunur: Sinyal (Beyaz/Sarı), 5V (Kırmızı) ve Toprak (Siyah/Kahverengi). ESC'nin kendi BEC devresini kullanmadığımız için Kırmızı kablo boşa bırakılır. Ancak **Siyah/Kahverengi (Toprak) kablosu, ESP32'nin GND pinlerinden birine MUTLAKA bağlanmalıdır.** Genellikle tüm ESC'lerin toprak kablolarını tek bir hatta birleştirip, bu hattı ESP32'nin herhangi bir GND pinine bağlamak en temiz yöntemdir.
- **ÖZET:** **ESP32'nin GND'si ile en az bir ESC'nin GND'si birbirine bağlanarak "Ortak Toprak" hattı oluşturulmak zorundadır.** Bu, tüm sistemin aynı elektriksel referans düzleminde konuşmasını sağlar ve siber-fiziksel bir sistemin en temel kuralıdır.

![Power Diagram](https://i.imgur.com/g8ePfXp.png)
*Fig. 1: Güç dağıtımı ve Ortak Toprak bağlantısını gösteren basitleştirilmiş şema.*
