# Donanım Bağlantı Şeması ve Güvenlik Notları

Bu doküman, "Wired-Cluster-Flight-System" projesinin donanım katmanını, özellikle güç dağıtımı ve sinyal bütünlüğü üzerine odaklanarak detaylandırmaktadır.

## 1. Güç Mimarisi ve "Brown-out" Riski

Dağıtık sistemimizdeki en kritik konulardan biri, tüm bileşenlere kararlı ve yeterli güç sağlanmasıdır. Sistem, bir master Android telefon ve ona bağlı birden fazla worker Android telefondan oluşur. Bu telefonlar, veri alışverişi için bir USB Hub üzerinden birbirine bağlanır.

**Kritik Uyarı:** Standart bir USB portu (PC veya telefon) genellikle 500mA ile 900mA arasında bir akım sağlayabilir. Ancak, sisteme bağlı olan her bir telefon, USB denetleyicileri ve diğer çevre birimleri (örneğin ESP32) toplamda bu limitin çok üzerine çıkabilir.

Eğer USB Hub sadece master telefonun USB portundan beslenirse, tüm sisteme yayılan bir **"Brown-out"** (voltaj düşmesi) durumu yaşanması kaçınılmazdır. Bu durum, bileşenlerin rastgele yeniden başlamasına, veri aktarımında bozulmalara ve genel sistem kararsızlığına yol açar.

### Çözüm: Harici Beslemeli UBEC

Bu sorunu çözmek için USB Hub, **harici bir 5V/3A UBEC (Ultimate Battery Eliminator Circuit)** ile beslenmelidir. UBEC, ana bataryadan (örneğin LiPo batarya) aldığı yüksek voltajı, kararlı bir 5V seviyesine düşürerek sisteme güvenilir bir güç kaynağı sağlar.

```
+-------------------+      +-------------------------+      +---------------------+
|  LiPo Batarya     |----->|   5V/3A UBEC            |----->|   Harici Beslemeli  |
|  (örn. 3S/11.1V)  |      | (Voltaj Regülatörü)     |      |   USB Hub (Güç Girişi)|
+-------------------+      +-------------------------+      +---------------------+
                                                                |
                                        +-----------------------+-----------------------+
                                        |                       |                       |
                               +------------------+    +------------------+    +------------------+
                               |  Master Node     |    |  Worker Node 1   |    |  Worker Node 2   |
                               |  (Redmi)         |    |  (S6 - IMU)      |    |  (A9 - Vision)   |
                               +------------------+    +------------------+    +------------------+
```

## 2. Sinyal Bütünlüğü ve Ortak Toprak (Common Ground)

Elektronik devrelerde kararlı bir iletişim için tüm bileşenlerin aynı referans voltaj seviyesine sahip olması gerekir. Bu referans noktasına **Toprak (Ground)** denir.

Master Node (Redmi) ile ESP32 arasındaki UART (seri) haberleşmesinde, sadece RX (Alıcı) ve TX (Verici) pinlerini bağlamak yeterli değildir. Eğer iki cihaz farklı güç kaynaklarından besleniyorsa (örneğin Redmi USB'den, ESP32 ayrı bir pilden), toprak potansiyelleri arasında fark oluşabilir. Bu fark, "1" ve "0" olarak yorumlanan sinyal seviyelerinin kaymasına neden olur ve veri bozulmalarına (data corruption) yol açar.

### Uygulama

Master Node'un USB-Seri dönüştürücüsü (eğer kullanılıyorsa) ile ESP32 arasında **ortak bir toprak hattı** çekilmelidir. Bu, her iki cihazın da aynı sıfır volt referansına sahip olmasını garanti eder.

- **ESP32'nin GND pini**, Master Node'a giden USB kablosunun GND hattına veya her iki cihazın da gücünü aldığı ana güç dağıtım kartının GND terminaline bağlanmalıdır.

```
  Master Node (örn. USB-TTL)                ESP32
+-------------------------+             +----------------------+
|                         |             |                      |
|           TXD o---------+------------>o RXD                  |
|                         |             |                      |
|           RXD o<---------+------------o TXD                  |
|                         |             |                      |
|           GND o---------+-------------+-----------o GND      |
|                         |             |                      |
+-------------------------+             +----------------------+

```

Bu basit fakat kritik bağlantı, sistemin seri haberleşme katmanının güvenilirliğini sağlar ve teşhisi zor olan rastgele hataları önler.
