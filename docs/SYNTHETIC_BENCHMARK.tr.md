# Prototipin doğrulanması (2026-12-22)

Ortam: Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, scikit-learn 1.8.0. Yalnızca CPU, rastgelelik tohumu 42. 200 sentetik eğitim, 160 test görüntüsü: 80'i eğitim kameralarından, 80'i arka plan ile etiket ilişkisinin bilinçli olarak tersine çevrildiği ayrı simüle kameradan.

| Sınıflandırıcı | Eğitimde görülen kamera doğruluğu | Test için ayrılan kamera doğruluğu |
|---|---:|---:|
| Görüntünün tamamında lojistik regresyon | %100 | %0 |
| Eşikleme uygulanan ön plan kontrol modeli | %100 | %100 |

Grup çakışmaları: 2; bölümler arası çekim olayı ve kodu çözülmüş piksel düzeyinde birebir çakışmalar: 0. Görüntünün tamamını kullanan sınıflandırıcı bilinen kameralarda ön plan maskelenince %100 doğruluğu korur; arka plan maskelenince %82,5'e düşer. Ayrılan kamerada arka plan kaldırılması doğruluğu %50'ye çıkarır, %100'e değil. Kontrol modeli ön plan maskelendiğinde 50 yüzde puan kaybeder, arka plan maskelendiğinde %100 doğrulukta kalır. Ölçülmüş sentetik sonuçlardır, yaban hayatı sonuçları değildir. Abartılan korelasyon yöntemi sınar; kontrol modeli genel amaçlı değildir.

O sırada dokuz unittest kontrolü geçti: geometri, kontrol alanı ve tekrarlanabilirlik, veri bölümü çakışması, eksik eğitim üst verisi, eksik eşleştirilmiş kontroller, manifest ve tahmin işlevi doğrulaması, makro F1 ve kontrollü kestirme deney.

O sırada belirlenen yayın koşulları: bilinen eğitim bölümleriyle gerçek görüntüler üzerinde bağımsız doğrulama, veri ve model izinleri, belirsizlik tahminlerini iyileştirme, açık lisans, paket/proje adı kontrolü, kod/güvenlik incelemesi ve tekrarlanabilir gerçek veri vaka çalışması.
