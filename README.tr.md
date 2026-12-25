<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder: fotokapan görüntüsü üzerinde bir büyüteç" width="240" />
  <h1>Finder</h1>
  <p><a href="README.md">English</a> · <a href="README.pt-BR.md">Português (BR)</a> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <strong>Türkçe</strong> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>Görüntü sınıflandırıcınız doğru özellikleri öğreniyor mu?</strong></p>
  <p>Finder, görüntü sınıflandırıcılarını ve veri kümelerini yerel, tekrarlanabilir kontrollerle kestirme öğrenme ve veri sızıntısı açısından inceler.</p>
  <a href="LICENSE">MIT lisansı</a> · <a href="docs/METHODOLOGY.md">Metodoloji</a> · <a href="experiments/REAL_PILOT.md">Gerçek görüntülerle pilot çalışma</a> · <a href="CONTRIBUTING.md">Katkıda bulunun</a>
</div>

> **Araştırma prototipi.** Finder, görüntülerdeki kontrollü değişikliklere karşı duyarlılığı ölçer ve veri kümesinin beyan edilen bölümlerini denetler. Bir sınıflandırıcıyı sertifikalandırmaz, nedenselliği kanıtlamaz veya önceden eğitilmiş bir modelin bir test görüntüsünü hiç görmediğini doğrulamaz.

*Bağlantılı ayrıntılı metodoloji ve gerçek görüntülerle ilgili rapor İngilizcedir. Bu README, grafiği ve sentetik karşılaştırma deneyi belgesi çevrilmiştir.*

## Neden Finder?

Hayvanları tanımak için eğitilen bir model, hayvanın kendisi yerine fotoğrafın arka planını tanıyarak doğru tahmin yapabilir. Kamera başka bir konuma taşındığında doğruluk düşebilir. Finder, veri bölümleri arasındaki örtüşmeyi kontrol eder, aynı görüntünün farklı bölgelerini maskeleyip tahminleri ve kamera bazındaki sonuçları karşılaştırır. Rapor çevrimdışı açılabilir. Finder bir denetim aracıdır, tür tanıma modeli değildir.

![Kontrollü sentetik karşılaştırma deneyinde ve gerçek görüntülerle pilot çalışmada gözlemlenen doğruluk](docs/assets/benchmark.tr.svg)

Sentetik deneyde, test için ayrılan kameralarda arka plan korelasyonu bilinçli olarak tersine çevrilir. Görüntünün tamamını kullanan modelin doğruluğu %100'den %0'a düşerken yalnızca ön planı kullanan kontrollü karşılaştırma modeli %100 doğrulukta kalır. Küçük ölçekli Caltech pilot çalışması, denetimin yaban hayatı fotoğraflarında çalıştığını doğrular; ancak ilk sınıflandırıcı yeni kameralarda yalnızca %50 doğruluğa ulaşır. Bu sonuçların hiçbiri modelin gerçek dünyadaki etkinliğini kanıtlamaz. Aynı küçük veri bölümü yeniden kullanıldığında, farklı özellik temsillerinden yararlanan iki keşif amaçlı karşılaştırma modeli de performans farkları göstermiştir. Tüm sonuçlar için pilot çalışma notlarına bakın.

**400 görüntüyle yeni çalışma:** [önceden belirlenmiş protokollü değerlendirme](experiments/LOCKED_RESULTS.md), dondurulmuş MobileNetV3 ile bilinen kameralarda %78, yeni kameralarda %56 doğruluk ölçtü; önceden belirlenen %65 hedefe ulaşılamadı. Ham piksel modeli %72 ve %56,5 elde etti. Olumsuz sonuç eksiksiz raporlandı; nedensel kestirme öğrenmeyi veya gerçek dünyada etkinliği kanıtlamaz.

**Bağımsız SWG çalışması (288 görüntü, 18 konum grubu):** [önceden belirlenmiş protokol sonuçlarında](experiments/SWG_RESULTS.md) dondurulmuş ResNet50 ayrılmış konumlarda %82,6, MobileNetV3 %84,7 doğruluk elde etti. Nesne maskelemesine tepki modele göre değişti; bunlar betimleyici sonuçlardır, nedensel değildir.

## Finder'ı kendiniz deneyin

İlk test için yaban hayatı fotoğraflarına, eğitilmiş bir modele veya API anahtarına ihtiyacınız yok. Demo, 360 sentetik görüntü üretir; bunların 200'üyle iki küçük sınıflandırıcıyı eğitir ve 160'ıyla değerlendirir. Python 3.10+, Git ve bağımlılıkların kurulumu için internet bağlantısı gerekir. GPU gerekmez.

[Git veya depo klonlamadan kurulum](docs/INSTALL.md) (İngilizce kılavuz).

1. Bir terminal açın (Windows'ta PowerShell; Linux/macOS'ta Terminal). İşletim sisteminize ait komut bloğunu satır satır kopyalayın. Komutlar Finder'ı indirir, yalıtılmış bir Python ortamı oluşturur, bağımlılıkları kurar ve karşılaştırma deneyini çalıştırır. git veya python komutu tanınmıyorsa Git ve Python'ı resmî web sitelerinden kurun, ardından terminali yeniden açın. finder klasörü zaten varsa git clone satırını atlayıp bu klasöre girin.

### 2. Windows (PowerShell)

```powershell
git clone https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[demo]"
.\.venv\Scripts\python.exe -m finder_audit demo --output runs/demo
```

### 2. Linux/macOS

```bash
git clone https://github.com/sayhigab/finder.git
cd finder
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[demo]"
.venv/bin/python -m finder_audit demo --output runs/demo
```

### 3. Raporunuzu açın

Terminalde Report: ile başlayan bir dosya yolu görüntülendiğinde runs/demo/report.html dosyasını tarayıcınızda açın. finder klasöründen Windows için aşağıdaki komutu kullanın veya Linux/macOS'ta dosyayı dosya yöneticinizden açın. audit.json dosyası makine tarafından okunabilen eşleştirilmiş tahminleri içerir. Demoyu tekrar çalıştırmak için runs/demo-2 gibi yeni bir çıktı klasörü seçin.

```powershell
Start-Process .\runs\demo\report.html
```

### 4. Gördüğünüz sonuçları anlayın

Bu bilinçli olarak yanlı oluşturulmuş sentetik karşılaştırma deneyinde, görüntünün tamamını gören model tanıdığı kameralarda %100, yeni kameralarda ise %0 doğruluğa ulaşır. Ön planı kullanan kontrollü model her iki durumda da %100 doğrulukta kalır. Orijinal ve maskelenmiş girdi satırlarını, örnek sayısını, doğruluk düşüşünü ve etiket değişikliklerini inceleyin. Demo, bilinen yapay bir kestirme yolu sınar; bu sonuçlar gerçek dünyadaki performansı yansıtmaz. Gerçek fotoğraflarla yapılan pilot çalışma ayrıca belgelenmiştir.

### 5. Çalışan bir örnekle denetimi deneyin

Demodan sonra, beraberinde gelen örnek adaptör basit bir şekil kuralı kullanarak oluşturulan manifesti denetleyebilir. Bu yalnızca bir gösterimdir; eğitilmiş veya kalibre edilmiş bir model değildir. İşletim sisteminize ait komut bloğunu çalıştırın, ardından runs/demo-custom/report.html dosyasını açın. Tekrarlanan çalıştırmalarda yeni bir çıktı klasörü kullanın.

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

## Kendi modelinizi denetleyin (ileri düzey)

[Yerel ONNX / torch.export veya TorchScript modelini denetleyin](docs/LOCAL_MODELS.md) (İngilizce kılavuz); Python adaptörü yazmak gerekmez.

[Yerel MLflow ile deneyleri karşılaştırın](docs/MLFLOW.md) (İngilizce kılavuz).

[Yerel HTML raporunu okuyun, çevirin veya özetleyin](docs/REPORT.md) (İngilizce kılavuz).

Dosya yolları manifest dosyasına göre bağıl olacak şekilde UTF-8 kodlamalı bir CSV oluşturun.

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

Her satır, etiketlenmiş tek bir görüntüyü ve tek bir sınırlayıcı kutuyu temsil eder (piksel koordinatları, üst sınır hariç). Gruplar kamera konumlarını, diziler ise kaydedilmiş çekim olaylarını temsil eder; istatistiksel bağımsızlığı garanti etmez. İşlevi etiket ve güven skoru döndüren, yerel ve içe aktarılabilir **güvenilir** bir Python adaptörü kullanın.

Aşağıdaki örnek, bağımsız bir model değil, adaptörün arayüz sözleşmesidir. Yer tutucuyu, gerçekten eğitilmiş modelinizin çıkarım işlemiyle değiştirin. Adaptör içe aktarılabilir ve güvenilir olmalıdır.

```python
def predict(image):
    # Run your own model on a PIL RGB image; return its predicted label and score.
    ...
```

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

Finder; grup ve dizi çakışmalarını, kodu çözülmüş piksel düzeyinde birebir aynı görüntüleri, grup ve sınıf bazında metrikleri, her kameraya eşit ağırlık veren doğruluğu ve yeterli kamera sayısı koşuluna bağlı bootstrap özetlerini raporlar. Ayrıca eşleştirilmiş etiket değişikliklerini, ön plan veya arka plan maskelendiğinde doğruluğu ve mümkün olduğunda eşit alana sahip arka plan kontrol bölgelerini değerlendirir. Orijinal görüntüleri veya yerel dosya yollarını raporlara kopyalamaz. Bununla birlikte, grup adları ve sınıf etiketleri hassas bilgiler içerebilir.

İsteğe bağlı: veri bölümleri arasındaki algısal benzerliği (64 bit fark karması) işaretlemek için denetim komutuna `--near-duplicates` ekleyin. Aday çiftler, özellikle sabit kamera arka planlarında incelenmelidir; sınır nedeniyle kesilen arama açıkça tamamlanmamış olarak belirtilir. [Metodolojiye](docs/METHODOLOGY.md) bakın.

**Yalnızca veri kümesi denetimi:** `finder-audit scan` ile model olmadan veri bölümü çakışmalarını inceleyin ve manuel inceleme kuyruğu oluşturun. İsteğe bağlı ikincil pHash adayları silmeden sıralar. `finder-audit review` insan kararlarını, `finder-audit iwildcam` WILDS üst verilerini doğrular; her çalıştırma `run.json` içinde yerel kaynak bilgisi kaydeder. [Komutlar, kaynaklar ve sınırlamalar](docs/UPSTREAM_DESIGN.md) ile [ölçülen karma karşılaştırmasına](experiments/HASH_CHALLENGE.md) bakın. Yerel Camtrap DP 1.0.2 paketleri için [üst veri ön denetimine ve gözden geçirilmiş yerel görüntü içe aktarmaya](docs/CAMTRAP_DP.md) bakın. Mikroskopi için [kuyu üst verisi ön denetimi](docs/MICROSCOPY_WELLS.md), görüntüleri açmadan beyan edilen kuyu, plaka ve parti bölümlerini inceler. [Görüş alanı ve kanal envanteri](docs/MICROSCOPY_SITES.md), edinim, kuyucuk ve görüş alanı bazında dosya kapsamını denetler. [Yerel TIFF denetimi](docs/MICROSCOPY_TIFFS.md), seçili gri tonlamalı kanalları bit derinliğini azaltmadan doğrular. [Açık tensör girdi sözleşmesi](docs/MICROSCOPY_TENSORS.md), RGB dönüşümü veya veriye göre öğrenilen ölçekleme olmadan sıralı float32 kanalları hazırlar. [Güvenilir yerel ONNX denetimi](docs/MICROSCOPY_ONNX.md), doğruluk iddiasında bulunmadan sınıflandırıcının girdi/çıktı uyumluluğunu doğrular. [Eşleştirilmiş kanal değiştirme denetimi](docs/MICROSCOPY_ABLATION.md), açık bir referans değeri ve değişmeyen girdi kontrolüyle sabit hedefin olasılık değişimini ölçer. [Test için plakaların ayrıldığı eğitim pilotu](experiments/CPJUMP1_CELLLINE_RESULTS.md), gerçek görüntülerde eğitilmiş iki kanallı bir temel modeli denetler ve görüntü edinme sırasının karıştırıcı etkisine işaret eder (İngilizce sonuçlar). [Görüntü edinme sırası ön denetimi](docs/MICROSCOPY_ACQUISITION.md), ayrı plakalarda bile etiketlerin bildirilen edinme sırasına göre ayrıldığını işaretler. Dizi düzeyindeki etiketler için [olay tahmin metrikleri](docs/SEQUENCE_PREDICTIONS.md), kare etiketlerini doğrulanmış saymadan bütün olayları değerlendirir. `finder-audit sequence-scores` ile olay etiketleri ve bilinen/yeni grup metrikleri üzerinden tüm kare olasılıklarını değerlendirin. [Zamansal yakınlık denetimi](docs/EVENT_TEMPORAL.md), açıkça bildirilen grup/saat aralıklarında bölümler arası olay çiftlerini sayar. [Zamansal inceleme bileşenleri](docs/TEMPORAL_COMPONENTS.md), kayıtları yeniden atamadan açık bir aralıkta geçişli komşuları gruplandırır. [Aday olay desteği](docs/CANDIDATE_SUPPORT.md), doğrulanmış taramadan benzersiz olay çiftlerini sayar; benzer kare çiftlerini bağımsız kabul etmez. [Sabit test kronolojisi](docs/EVENT_CHRONOLOGY.md), değişmeyen bir gelecek test penceresinden önce açık zaman aralıklarında varsayımsal eğitim desteğini karşılaştırır. [Eşleştirilmiş olay tahminleri](docs/PAIRED_EVENT_PREDICTIONS.md), eşleşmeyen kayıtları dışlamadan aynı beyan edilmiş test olaylarındaki iki eksiksiz tahmin kümesini karşılaştırır. İsteğe bağlı `--class-support`, dengeli doğruluk ekler ve tahminlerin tek sınıfa yoğunlaştığını gösterir. Eksiksiz kare olasılığı dışa aktarımları için ortak sınıf sırasıyla `finder-audit paired-sequence-scores` kullanın. Her sabit test kapsamındaki anonim sınıf duyarlılığı ve dengeli doğruluk için `--class-support` ekleyin. Her iki dizi olasılığı komutunda da `--calibration` seçeneği olay düzeyindeki Brier skoru, logaritmik kayıp ve güvenilirliği inceler; küçük örneklemler yorumlamayı sınırlar.

[Kontrollü konum denetimi](docs/POSITION_AUDIT.md): sabit dolgulu bir tuvalde değişmemiş görsel içeriğin konumunu değiştirerek tam olay olasılıklarını ve tekrarlanan merkez kontrolünü karşılaştırır. Konum duyarlılığı, kestirme yol öğreniminin kanıtı değildir.

[Bağımsız Copydays deneyi](experiments/COPYDAYS_RESULTS.md): sabit karmalar ağır biçimde düzenlenmiş kopyaların çoğunu kaçırdı (birleşimde bile 8/229). Tam tarama veri sızıntısı olmadığını kanıtlamaz.

[Çevrimdışı görsel inceleme](docs/VISUAL_REVIEW.md) (İngilizce kılavuz): küçük resimleri karşılaştırın ve tam CSV dosyasını indirin. Özel HTML dosyası görseller içerir.

[Deneysel geometrik tarama](docs/GEOMETRY.md), karma ön filtresi olmadan eşleşen yerel bölgeleri arar.

## Kanıtlar ve mevcut durum

- [Kontrollü sentetik karşılaştırma deneyi](docs/SYNTHETIC_BENCHMARK.tr.md): 200 eğitim görüntüsü, 160 test görüntüsü.
- [Gerçek görüntülerle pilot çalışma](experiments/REAL_PILOT.md): 120 fotoğraf, altı kamera, iki tür ve her çekim olayından seçilen bir görüntü.
- [Metodoloji ve sınırlamalar](docs/METHODOLOGY.md): deney tasarımı, sonuçların yorumlanması ve kanıt eşikleri.
- [Yol haritası](ROADMAP.md): gerçek verilerde daha güçlü karşılaştırma modeli, grup yapısını dikkate alan belirsizlik ölçümleri ve entegrasyonlar.

## Geliştirme

```bash
python -m unittest discover -s tests -v
```

Kod [MIT lisansı](LICENSE) ile yayımlanmaktadır. Bu lisans, harici verilerin veya model ağırlıklarının lisanslarını değiştirmez. Bu depo yaban hayatı görüntüleri veya dış kaynaklardan alınmış model ağırlıkları içermez.

Bilimsel temeller: [Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
