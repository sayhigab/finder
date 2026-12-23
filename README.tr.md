<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder: fotokapan görüntüsü üzerinde bir büyüteç" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <a href="README.pt-BR.md">Português (BR)</a> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <strong>Türkçe</strong> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>Bir görsel modelin gerçekte hangi özelliklere dayandığını keşfedin.</strong></p>
  <p>Görüntü sınıflandırıcıları için kestirme öğrenmeyi (shortcut learning) ve veri sızıntısını inceleyen yerel, tekrarlanabilir denetimler.</p>
  <a href="LICENSE">MIT lisansı</a> · <a href="docs/METHODOLOGY.md">Metodoloji</a> · <a href="experiments/REAL_PILOT.md">Gerçek görüntülerle pilot çalışma</a> · <a href="CONTRIBUTING.md">Katkıda bulunun</a>
</div>

> **Araştırma prototipi.** Finder, görüntülerdeki kontrollü değişikliklere karşı duyarlılığı ölçer ve veri kümesinin beyan edilen bölümlerini denetler. Bir sınıflandırıcıyı sertifikalandırmaz, nedenselliği kanıtlamaz veya önceden eğitilmiş bir modelin bir test görüntüsünü hiç görmediğini doğrulamaz.

*Ayrıntılı bağlantılı belgeler ve grafik şimdilik İngilizcedir.*

## Neden Finder?

Bir sınıflandırıcı, karedeki hayvan yerine kameranın konumunu tanıyabilir. Bilinen konumlardaki yüksek başarı, model yeni bir konumla karşılaştığında ortadan kalkabilir. Finder; veri bölümlerinin denetlenmesini, görüntüler üzerinde eşleştirilmiş müdahaleleri, grup bazında metrikleri ve çevrimdışı bir raporu tek bir iş akışında birleştirir.

![Kontrollü sentetik karşılaştırma deneyinde ve gerçek görüntülerle pilot çalışmada gözlemlenen doğruluk](docs/assets/benchmark.svg)

Sentetik deneyde, test için ayrılan kameralarda arka plan korelasyonu bilinçli olarak tersine çevrilir. Görüntünün tamamını kullanan modelin doğruluğu %100'den %0'a düşerken yalnızca ön planı kullanan kontrollü karşılaştırma modeli %100 doğrulukta kalır. Küçük ölçekli Caltech pilot çalışması, denetimin yaban hayatı fotoğraflarında çalıştığını doğrular; ancak ilk sınıflandırıcı yeni kameralarda yalnızca %50 doğruluğa ulaşır. Bu sonuçların hiçbiri modelin gerçek dünyadaki etkinliğini kanıtlamaz. Aynı küçük veri bölümü yeniden kullanıldığında, farklı özellik temsillerinden yararlanan iki keşif amaçlı karşılaştırma modeli de performans farkları göstermiştir. Tüm sonuçlar için pilot çalışma notlarına bakın.

## Hızlı başlangıç

Python 3.10 veya üzeri gerekir. GPU ya da API anahtarı gerekmez.

```bash
git clone https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
# Activate: source .venv/bin/activate (Linux/macOS)
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[demo]"
finder-audit demo --output runs/demo
```

`runs/demo/report.html` dosyasını bir tarayıcıda açın. Beraberindeki JSON dosyası eşleştirilmiş tahminleri içerir. Demo, önceden yazılmış sonuçları tekrar göstermek yerine sınıflandırıcıları gerçekten eğitir.

## Kendi modelinizi denetleyin

Dosya yolları manifest dosyasına göre bağıl olacak şekilde UTF-8 kodlamalı bir CSV oluşturun.

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

Her satır, etiketlenmiş tek bir görüntüyü ve tek bir sınırlayıcı kutuyu temsil eder (piksel koordinatları, üst sınır hariç). Gruplar kamera konumlarını, diziler ise birbirinden bağımsız çekim olaylarını temsil eder. İşlevi etiket ve güven skoru döndüren, yerel ve içe aktarılabilir **güvenilir** bir Python adaptörü kullanın.

```python
def predict(image):
    # Run your own model on a PIL RGB image; return its predicted label and score.
    ...
```

```bash
finder-audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

Finder; grup ve dizi çakışmalarını, kodu çözülmüş piksel düzeyinde birebir aynı görüntüleri, grup ve sınıf bazında metrikleri, her kameraya eşit ağırlık veren doğruluğu ve yeterli kamera sayısı koşuluna bağlı bootstrap özetlerini raporlar. Ayrıca eşleştirilmiş etiket değişikliklerini, ön plan veya arka plan maskelendiğinde doğruluğu ve mümkün olduğunda eşit alana sahip arka plan kontrol bölgelerini değerlendirir. Orijinal görüntüleri veya yerel dosya yollarını raporlara kopyalamaz. Bununla birlikte, grup adları ve sınıf etiketleri hassas bilgiler içerebilir.

İsteğe bağlı: veri bölümleri arasındaki algısal benzerliği (64 bit fark karması) işaretlemek için denetim komutuna `--near-duplicates` ekleyin. Aday çiftler, özellikle sabit kamera arka planlarında incelenmelidir; sınır nedeniyle kesilen arama açıkça tamamlanmamış olarak belirtilir. [Metodolojiye](docs/METHODOLOGY.md) bakın.

## Kanıtlar ve mevcut durum

- [Kontrollü sentetik karşılaştırma deneyi](docs/SYNTHETIC_BENCHMARK.md): 200 eğitim görüntüsü, 160 test görüntüsü.
- [Gerçek görüntülerle pilot çalışma](experiments/REAL_PILOT.md): 120 fotoğraf, altı kamera, iki tür ve her çekim olayından seçilen bir görüntü.
- [Metodoloji ve sınırlamalar](docs/METHODOLOGY.md): deney tasarımı, sonuçların yorumlanması ve kanıt eşikleri.
- [Yol haritası](ROADMAP.md): gerçek verilerde daha güçlü karşılaştırma modeli, grup yapısını dikkate alan belirsizlik ölçümleri ve entegrasyonlar.

## Geliştirme

```bash
python -m unittest discover -s tests -v
```

Kod [MIT lisansı](LICENSE) ile yayımlanmaktadır. Bu lisans, harici verilerin veya model ağırlıklarının lisanslarını değiştirmez. Bu depo yaban hayatı görüntüleri veya dış kaynaklardan alınmış model ağırlıkları içermez.

Bilimsel temeller: [Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
