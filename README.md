# Kripto Para İndikatörlerinin Doğal Dil İşleme ile Anlamlandırılması ve Açıklanması

**Kaan Berkay Bilgen · İleri Doğal Dil İşleme · Aralık 2026**

Prototip, geçmiş bir işlem gününün teknik göstergeleri hakkında sorulan Türkçe soruları yanıtlar. Örneğin “MACD sinyal çizgisinin üzerinde mi?” bugünkü iki değeri, “Bugün kesişim oldu mu?” ise birbirini izleyen iki günün sıralamasını gerektirir. Demo, her yanıtın altında ilgili sayıları gösterir.

## Teslim dosyaları

- [Proje ve makale ZIP paketi](teslim/Proje_Kripto_Gostergeleri_DDI.zip)
- [Makale PDF](makale/Makale_Kripto_Gostergeleri_DDI.pdf)
- [Makale Word](makale/Makale_Kripto_Gostergeleri_DDI.docx)

## Demoyu açma

[Canlı demoyu aç](https://yukseklisansproje.vercel.app/). Çevrimdışı kullanım için aşağıdaki adımları izleyin.

Arşivi çıkarın ve `demo.html` dosyasına çift tıklayın. Güncel bir tarayıcı yeterlidir. Fiyatlar, hesaplanmış göstergeler, Türkçe yanıtlar ve eğitilmiş yönlendirme modeli dosyanın içine gömülüdür. **Çift kesişim örneğini aç** seçeneğiyle 5 Ocak 2025 BTC/USDT kaydına gidin. MACD ve SMA çizgilerinin önceki güne göre nasıl yer değiştirdiğini yanıtın altındaki kanıt tablosundan inceleyebilirsiniz.

## Deneyi yeniden üretme

Proje klasöründe Python 3.10 veya üzeriyle aşağıdaki komutları çalıştırın. Ana deney internet, API anahtarı ve ek Python paketi gerektirmez. Windows'ta Python komutu `py -3` olabilir.

```sh
python3 -m unittest discover -s tests -v
python3 run.py
```

İkinci komut, paketlenmiş veriyle göstergeleri ve anlatımları hesaplar, doğrusal modelleri eğitir, dört yöntemi değerlendirir, `results/` dosyalarını ve çevrimdışı demoyu yeniden oluşturur. MiniLM karşılaştırmasını paketteki sabit vektörlerle tekrarlar. Fiyat dosyası yolu ile çıktı yolları için `python3 run.py --help` komutunu kullanabilirsiniz. Deneyin raporlanan fiyat dönemi 2025 takvim yılıdır.

## Türkçe soruların yönlendirilmesi

`data/sorular.tsv` proje için hazırlanmış ve sekiz sınıfa ayrılmış 352 soru içerir. Aynı ifade ailesinin tüm örnekleri aynı bölümdedir. Sözlük, sınıf merkezleri ve doğrusal katsayılar 192 eğitim sorusundan elde edilir. Ret eşikleri ve tarayıcıda kullanılacak iki doğrusal aday arasındaki seçim için 64 geliştirme sorusu kullanılır. Testte yeni ailelerden gelen 96 soru vardır. Yedi yanıt konusu kapanış, RSI, MACD, hareketli ortalama, kesişim, gösterge uyumu ve özettir. Sekizinci sınıf kapsam dışı istektir.

| Yöntem | Geliştirme makro F1 | Testte doğru | Test makro F1 | Bozuk yazım makro F1 |
|---|---:|---:|---:|---:|
| Anahtar sözcük | 0,662 | 55/96 | 0,515 | 0,509 |
| Sözcük TF-IDF | 0,648 | 69/96 | 0,679 | 0,599 |
| Sözcük + karakter TF-IDF | 0,820 | 79/96 | 0,791 | 0,692 |
| MiniLM + sınıf merkezi | 0,679 | 71/96 | 0,718 | 0,541 |

Tarayıcı modeli **Sözcük + karakter TF-IDF** oldu. Desteklenen 84 test sorusunun 77 tanesinde hem yanıt türü hem metindeki olgular doğruydu. Kapsam dışı 12 sorudan 2 tanesi doğru reddedildi. Bozuk yazım deneyi aynı test sorularının değiştirilmiş sürümlerini kullanır. İfade ailesi düzeyinde 2.000 eşleştirilmiş bootstrap tekrarı, sınıf bazında ölçütler ve karışıklık matrisleri `results/soru_metrikleri.json` dosyasındadır. Modelin bir soruyu yanlış yönlendirdiği örnekler demoda incelenebilir.

## Fiyat verisi ve sayısal doğrulama

- Kaynak [Binance Public Data](https://github.com/binance/binance-public-data). BTCUSDT, ETHUSDT ve SOLUSDT için UTC günlük mumlar kullanılır.
- Ekim 2024–Aralık 2025 dönemindeki 45 parite-ay arşivinde 1.371 günlük mum vardır. İlk 276 parite-gün göstergeleri başlatır. 2025 yılındaki 1.095 parite-gün değerlendirmeye girer.
- Kaynak URL'leri ve SHA-256 özetleri `data/manifest.json` dosyasındadır. Ham arşivler `data/raw/`, dönüştürülen OHLCV serileri `data/prices.csv` altındadır. İsteğe bağlı `python3 download_data.py` komutu arşivleri kaynaktan yeniden indirir ve özetleri doğrular.
- `core.py` RSI(14) için Wilder düzeltmesini, MACD için ilk kapanışla başlatılan EMA(12)−EMA(26) ve dokuz dönemlik sinyal EMA'sını, SMA için 20/50 kapanış ortalamalarını uygular. RSI<30 aşırı satım, RSI>70 aşırı alımdır. Eşiklerin kendisi nötrdür. Yatay seride RSI=50 alınır.
- Kesişim önceki ve bugünkü farkın yönüne göre belirlenir. Eşitlik toleransı 10⁻¹⁰'dur. Sıfıra temas olay oluşturmaz, eşitlikten çıkış oluşturur. Gösterge uyumu MACD−sinyal ve SMA20−SMA50 işaretlerinin aynı yönde olup olmadığını betimler. Metindeki sayılar iki ondalıkla sunulur. Yön ve konum hesabı tam hassasiyetle yapılır.
- `evaluation.py` bağımsız olarak 40 basamaklı Decimal aritmetiğiyle hesap yapar ve günlük raporların iddialarını ayrıştırır. Olay odaklı günlük raporlar 7.665 sayı, 7.665 durum ve 123 gerçekleşmiş kesişimi doğru aktardı. Ayrı bir deneyde 3.408 kasıtlı metin bozulmasının tamamı yakalandı. Özgün 1.095 tam raporun hiçbiri yanlış reddedilmedi.
- `grounding.py` günlük kayda ve önceki güne dayalı yedi soru yanıtı üretir. `answer_check.py` metindeki birimleri, sayıları, yönleri ve olayları ayrı kalıplarla denetler. 7.665 / 7.665 soru yanıtı bu kontrollü denetimi geçti.

Soru kümesinin nasıl hazırlandığı `data/SORU_KUMESI.md`, deneyin seçim ve ölçüm kuralları `data/DENEY_PROTOKOLU.md` dosyasındadır. İnsan okuyucularla anlaşılırlık ve gerçek kullanıcı sorularındaki başarı bu çalışmada ölçülmedi. Kodlama, deney sorularının hazırlanması ve yazımda üretken yapay zekâ desteği kullanıldı.

## Dosya rehberi

| Dosya | İçerik |
|---|---|
| `makale/` | Teslim arşivinde PDF, düzenlenebilir Word belgesi, metin ve kaynaklar |
| `PROJE_OZETI.md` | Bulgular ve demoda izlenebilen örnek |
| `results/records.jsonl`, `results/indicators.csv` | Günlük göstergeler, raporlar ve soru yanıtları (JSONL), sayısal gösterge tablosu (CSV) |
| `results/metrics.json`, `results/perturbations.jsonl` | Üretim denetiminin sonuçları ve uygulanan metin bozulmaları |
| `results/soru_modeli.json`, `results/soru_metrikleri.json`, `results/soru_tahminleri.jsonl` | Tarayıcı katsayıları, değerlendirme ve dört yöntemin soru bazında kararları |
| `soru_modeli.py`, `soru_deneyi.py`, `inference.js` | Soru sınıflandırıcıları, deney düzeni ve tarayıcı çıkarımı |
| `data/minilm_vektorleri.json`, `minilm_vektorleri.py` | Sabit kodlayıcıdan alınan 384 boyutlu soru vektörleri ve isteğe bağlı üretim kodu |

## MiniLM vektörlerini baştan hesaplama

Bu isteğe bağlı işlem için kullanılan ortam Python 3.12, NumPy 2.3.5, ONNX Runtime 1.22.1 ve tokenizers 0.21.4'tür. Sabitlenmiş kodlayıcı [multilingual MiniLM-L12-v2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42) sürümüdür. Deney CPU üzerinde `model_qint8_arm64.onnx` dosyasıyla yürütüldü. Kodlayıcı dosyaları ilk çalıştırmada indirilir ve SHA-256 ile doğrulanır.

```sh
python3 -m pip install numpy==2.3.5 onnxruntime==1.22.1 tokenizers==0.21.4
python3 minilm_vektorleri.py --cache minilm-cache
python3 run.py
```

Kodlayıcı SHA-256 `783fea82d71a58179b830a4dbd2d58447e640609e98eedf9ffa12622d375a672`. Tokenizer SHA-256 `2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8`. Paket içindeki dondurulmuş vektörler 352 özgün ve 96 değiştirilmiş soru metnini kapsar.
