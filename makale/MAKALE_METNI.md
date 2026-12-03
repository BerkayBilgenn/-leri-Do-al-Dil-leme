# Kripto Para İndikatörlerinin Doğal Dil İşleme ile Anlamlandırılması ve Açıklanması

Türkçe sorulardan günlük göstergelere ve sayısal kanıta

Kaan Berkay Bilgen · Bilgisayar Mühendisliği Yüksek Lisans
İleri Doğal Dil İşleme, Aralık 2026


## Öz

Bir teknik gösterge sorusuna güvenilir bir yanıt vermek için sistemin hem soruyu anlaması hem de doğru günün verisini aktarması gerekir. Bu çalışmada BTC, ETH ve SOL için 1.095 günlük gözlemden Türkçe açıklamalar üretildi. Soru yönlendirme deneyinde 352 etiketli soru, ifade ailelerine göre eğitim, geliştirme ve test bölümlerine ayrıldı. Anahtar sözcük kuralları, iki doğrusal sınıflandırıcı ve çok dilli MiniLM cümle vektörleri karşılaştırıldı. Geliştirme bölümünde seçilen tarayıcı modeli (Sözcük + karakter) 96 test sorusunda 0,791 makro F1 ve 79/96 doğru karar elde etti. Günlük raporlar 123 kesişimi doğru aktardı. Sonuçlar, sayısal tutarlılık ile soruya uygunluk arasındaki farkı aynı deneyde görünür kılar.

Anahtar sözcükler — Türkçe doğal dil üretimi, niyet sınıflandırma, anlamsal tutarlılık, kripto para göstergeleri.


## Abstract

This study connects Turkish questions to daily cryptocurrency indicators through intent classification and grounded text generation. We evaluated four routing methods on 352 authored questions partitioned by paraphrase family. The browser model achieved a macro F1 of 0.791 on 96 held-out questions. Numerical verification covered 1,095 daily records and 123 crossover events. We report routing errors separately from factual errors in the generated explanations.


## 1. Araştırma sorusu

“MACD sinyal çizgisinin üzerinde mi?” ile “MACD bugün sinyal çizgisini yukarı kesti mi?” soruları aynı iki sayıyı anabilir. İlkine bugünkü değerler yeter. İkincisi için dünkü sıralama da gerekir. Çalışmanın temel sorusu, Türkçe bir ifadenin gerektirdiği karşılaştırmayı seçip sonucu izlenebilir bir cümleyle aktarmanın ne ölçüde mümkün olduğudur.

Doğal dil üretiminde içerik seçimi ve dilsel gerçekleştirme ayrımı bu tasarımı yönlendirdi. Soru, aktarılacak bilgiyi belirler. Günlük gösterge kaydı da hangi sayının ve hangi yön ifadesinin kullanılabileceğini sınırlar. [1]


## 2. Veri ve deney birimleri

Fiyat gözlemleri Binance Spot günlük mum arşivlerinden alındı. Her gözlem parite ve UTC tarihiyle tanımlanır. Göstergelerin girdisi günlük kapanıştır. Kaynağın SHA-256 özetleriyle 45 aylık arşiv doğrulandı. UTC zaman damgaları 2024 verisinde milisaniye, 2025 verisinde mikrosaniye olarak çözüldü. [4]

Her paritede 1 Ekim–31 Aralık 2024 arasındaki 92 gün göstergeleri başlatır. 2025 takvim yılındaki 365 gün değerlendirmeye girer. Böylece 1.371 ham gözlemin 276’sı başlangıç için kullanılır. İzleyen güne ait bilgi hesaplara girmez. Para birimi USDT’dir.

Tablo 1. Değerlendirilen kayıtlar ve iki günlük farktan elde edilen olaylar.

Parite | Gün | MACD kesişimi | SMA kesişimi | Yönler farklı
--- | --- | --- | --- | ---
BTCUSDT | 365 | 33 | 9 | 219
ETHUSDT | 365 | 35 | 5 | 200
SOLUSDT | 365 | 35 | 6 | 197


### 2.1. Türkçe soru kümesi

Proje için üretken yapay zekâ desteğiyle 352 Türkçe soru yazıldı. Etiketler kapanış, RSI, MACD, hareketli ortalama, kesişim, gösterge uyumu, günlük özet ve kapsam dışı istektir. Kesişim, iki gün arasındaki sıralama değişimini sorar. Uyum, aynı gün MACD–sinyal ve SMA20–SMA50 farklarının işaretlerini karşılaştırır. Özet ise sistemden birden fazla göstergenin birlikte yorumlanmasını ister.

Aynı anlatım yaklaşımının dört ifadesi bir aile oluşturur. Her sınıftaki 11 aile bölümler arasında bütün olarak dağıtıldı. Eğitim ile test arasında aynı aile veya normalleştirme sonrası bire bir aynı soru bulunmaz. Aynı teknik terimler doğal olarak birden fazla bölümde geçer. Soru kümesindeki sınıf dengesi bir deney tercihidir.

Tablo 2. Soruların bölünmesi. Her bölümde sekiz etiket bulunur.

Bölüm | Aile | Soru | Sınıf başına soru
--- | --- | --- | ---
Eğitim | 48 | 192 | 24
Geliştirme | 16 | 64 | 8
Test | 24 | 96 | 12

Kapsam dışı sorular da etiketlendi. Örneğin gelecek fiyatı soran bir istek, içinde “RSI” geçse bile tarihsel bir RSI yanıtıyla karşılanamaz. Görev odaklı sistemlerde desteklenmeyen isteklerin ayrı değerlendirilmesi, Larson ve arkadaşlarının deney tasarımında da ele alınır. [7]


## 3. Göstergeden Türkçe yanıta

Her gün için kapanış, RSI, MACD, sinyal, histogram, SMA20 ve SMA50 hesaplanır. Basit hareketli ortalama son n kapanışın aritmetik ortalamasıdır. Üstel ortalama ilk kapanışla başlar ve her yeni kapanışa 2/(n+1) ağırlık verir. MACD, 12 ve 26 günlük üstel ortalamaların farkıdır. Sinyal, MACD’nin dokuz dönemlik üstel ortalamasıdır. Histogram bu iki çizginin farkını verir. [6]

RSI için ilk 14 değişimin kazanç ve kayıp ortalamaları alınır. Sonraki değerler Wilder düzeltmesiyle güncellenir. Ortalama kayıp sıfırsa RSI 100, ortalama kazanç sıfırsa 0, ikisi de sıfırsa 50 seçilir. Bu uygulamada RSI 30’un altındaysa aşırı satım, 70’in üzerindeyse aşırı alım bölgesindedir. Sınır değerleri nötr kabul edilir. [5]

Kesişim iki ardışık günün farkından çıkarılır. Önceki fark sıfır ya da negatifken yeni fark pozitifse yukarı kesişim vardır. Ters geçiş aşağı kesişimdir. Eşitlik toleransı 10⁻¹⁰’dur. Sıfıra temas tek başına olay oluşturmaz. Eşitlikten çıkış olay sayılır. Konum ve değişim etiketleri yuvarlamadan önce hesaplanır.


### 3.1. Sorunun hedefini seçme

İlk karşılaştırıcı, kapsam kontrolünden sonra sabit anahtar sözcük kurallarını çalıştırır. İki öğrenilmiş doğrusal modelde eğitim sorularından sözcükler ve ardışık sözcük çiftleri çıkarılır. Karma sürüm bunlara sözcük sınırlarında 3–5 karakterlik diziler ekler. TF-IDF, bir özelliğin soru içindeki sıklığını ve eğitim soruları arasındaki yaygınlığını birlikte kullanır. [8]

Ağırlık (1+ln tf) × [1+ln((1+N)/(1+df))] olarak hesaplanır. Sözcük ve karakter blokları ayrı L2 normuna getirilir ve eşit ağırlıkla birleştirilir. Lojistik regresyon katsayıları ortalama çapraz entropi ve L2 cezasıyla öğrenilir. Ceza katsayısı 0,001, adım boyu 8, tam yığın güncelleme sayısı 72’dir.

Dördüncü yöntemde önceden eğitilmiş çok dilli MiniLM, her soruyu 384 boyutlu bir vektöre kodlar. Sabit ONNX modelinin çıktıları dikkat maskesiyle ortalanır ve birim norma getirilir. Eğitim örneklerinin sınıf başına ortalaması normalize edilir. Her sorgu en yakın merkeze kosinüs benzerliğiyle atanır. Softmax öncesi katsayı 12’dir. Kodlayıcı ağırlıkları sabit tutulmuştur. [9]


### 3.2. İçerik planı

Seçilen soru türü, kullanılacak olguları ve kanıt tablosunun sütunlarını belirler. Örneğin kesişim yanıtı iki gösterge çiftinin dün ve bugün hangi sırada olduğunu okur. Gün özetinde bir kesişim varsa ilk cümle ona ayrılır. Aşırı RSI bölgesi ve ardından günlük kapanış değişimi diğer önceliklerdir. Sayılar Türkçe ondalık virgülle ve ölçü birimiyle gösterilir.


## 4. Yönlendirme deneyi

Her yöntemde aynı açık kapsam kuralları uygulanır. Öğrenilmiş sınıf skorları için ret eşiği yalnız geliştirme bölümünde seçilir. Aday eşikler 0 ve 0,20–0,60 arasında 0,05 aralıklıdır. Makro F1 eşitse daha az kapsam dışı soruyu yanlış kabul eden eşik tercih edilir. Tarayıcı modeli, iki doğrusal aday arasından geliştirme makro F1 değeriyle seçilir. MiniLM araştırma karşılaştırmasında yer alır.

Tablo 3. Aynı 96 test sorusunda niyet başarısı. Makro F1 sekiz sınıfa eşit ağırlık verir.

Yöntem | Gel. F1 | Test F1 | Doğru / 96 | Yazım F1
--- | --- | --- | --- | ---
Anahtar sözcük | 0,662 | 0,515 | 55 | 0,509
Sözcük | 0,648 | 0,679 | 69 | 0,599
Sözcük + karakter | 0,820 | 0,791 | 79 | 0,692
MiniLM + sınıf merkezi | 0,679 | 0,718 | 71 | 0,541

Canlı demoya alınan sözcük + karakter modelinde ret eşiği 0,00 oldu. Bu model 84 desteklenen test sorusundan 77 tanesine doğru türde, denetimi geçen bir yanıt verdi. Desteklenmeyen 12 sorudan 2 tanesini reddetti. Desteklenen sorularda 1 yanlış ret, kapsam dışında 10 yanlış kabul görüldü.

Karma ve sözcük modelleri arasındaki test makro F1 farkı 0,111 oldu. Sınıf içinde aynı ifade ailelerini iki model için birlikte yeniden örnekleyen 2.000 bootstrap tekrarında %95 yüzdelik aralık [0,057, 0,168] bulundu. Her sınıfta yalnız üç test ailesi olduğu için aralık, bu soru tasarımına duyarlılığı gösterir.

Yazım koşulu aynı sorulara uygulandı. Türkçe karakterler ASCII karşılıklarına çevrildi ve mümkün olan en uzun sözcüğün ortasına yakın iki harf yer değiştirdi. Tablonun son sütunu bu metinlerdeki makro F1 değeridir. Eşleştirilmiş sürümler test örnek sayısını artırmaz.


### 4.1. Hata örnekleri

Tablo 4. Kesişim, kapsam dışı ve RSI sınıflarında ilk yanlış karar.

Test sorusu | Beklenen | Model
--- | --- | ---
Dünden bugüne üstteki çizgi değişti mi, MACD ve sinyal için bunu söyler misin? | Kesişim | MACD
MACD formülünü nasıl türetebilirim? | Kapsam dışı | MACD
RSI kadranını gün sonu itibarıyla nasıl okursun? | RSI | Özet

Model 12 kesişim sorusunun beşini kaçırdı. Kapsam dışındaki hatalar, formül açıklaması ve pariteler arası karşılaştırma gibi bir gösterge adını içeren fakat farklı işlem gerektiren sorularda görüldü.

Şekil 1. Tarayıcı modelinin her sınıfta doğru yönlendirdiği test sorusu sayısı.

![Sınıfa göre doğru test kararı](sekil_1_siniflar.png)


## 5. Üretilen açıklamaların denetimi

Sayısal referans kapanış serisinden bağımsız kodla hesaplandı. Üretici kayan noktalı yineleme kullanırken denetim modülü üstel ve Wilder ortalamalarını 40 basamaklı Decimal aritmetiğinde ağırlıklı toplamla yeniden hesaplar. En büyük mutlak fark 7,76 × 10⁻¹¹’in altında kaldı. Farkın işareti, RSI bölgesi ve kesişim sınıfları ayrı kurallarla denetlendi.

Kontrollü Türkçedeki sayılar ve ilişkiler son metinden ayrıştırılır. Bu yaklaşım, veriden belgeye üretimde kullanılan bilgi çıkarımı ölçümleriyle ilişkilidir. [2]

Dhingra ve arkadaşlarının kaynak tabloya dayanan değerlendirme yaklaşımı, sözcük benzerliğinin bir ifadenin veriye uygunluğunu tek başına belirleyemediğini gösterir. Buradaki denetim, doğrudan hesaplanan olguları ve açıklamada kullanılan birimleri karşılaştırır. [3]

Tablo 5. Günlük rapordaki doğru sayı, doğru durum ve doğru pozitif kesişim sayıları.

Günlük rapor | Sayı / 7.665 | Durum / 7.665 | Olay / 123
--- | --- | --- | ---
Sayısal şablon | 7665 | 0 | 0
Uyum cümlesi çıkarılmış | 7665 | 6570 | 123
Tüm olgular | 7665 | 7665 | 123

Uyum cümlesi çıkarıldığında durum kapsamı 6/7’ye (%85,71) iner. Bu düşüş içerik planında bir alanın çıkarılmasının doğrudan sonucudur. Soruya özel yedi tür için ayrıca üretilen 7.665 yanıtın 7.665 tanesi, kendi türüne ait metin denetimini geçti. Bu sayım, sistemin doğru soru türünü seçme başarısından ayrı tutuldu.

Olay odaklı raporların kopyalarına kontrollü hatalar eklendi. 1.095 RSI değeri değiştirildi, 1.095 ilişki ters çevrildi, 1.095 sayı silindi ve 123 kesişimin yönü değiştirildi. Denetim 3.408 müdahalenin tamamını yakaladı. 1.095 özgün tam raporun hiçbirini reddetmedi. Bu ölçümün kapsamı tanımlı metin kalıpları ve bu dört hata türüdür.


### 5.1. İki zıt kesişimin görüldüğü gün

5 Ocak 2025 gününün BTC/USDT kaydında “Bugün bir kesişim oldu mu?” sorusuna verilen kesişim yanıtı aşağıdadır.

“Bu kapanışta MACD sinyal çizgisinin üzerine çıkarken 20 günlük ortalama 50 günlük ortalamanın altına indi.”

Tablo 6. Örnek yanıtı doğrulayan kapanış farkları (USDT, yuvarlanmış).

Gösterge farkı | 4 Ocak | 5 Ocak
--- | --- | ---
MACD − sinyal | -39,53 | 97,02
SMA20 − SMA50 | 236,86 | -303,42


## 6. Tartışma ve sonuç

Bu testte en yüksek makro F1 değerini Sözcük + karakter elde etti (0,791). Soru yönlendirme hataları, serbest Türkçe ifadelerin gösterge tablosunda hangi alanı işaret ettiğini belirlemenin ayrı bir problem olduğunu gösteriyor. Kesişim örneğinde önceki günün değerlerini göstermek, iki zıt ifadenin nasıl aynı anda doğru olabildiğini okuyucunun incelemesini sağlıyor.

Yanıt başarısı, beklenen sınıfın seçilmesi ve metindeki olguların doğrulanmasıyla ölçüldü. Bir yanıtın sorudaki bütün ayrıntıları karşılayıp karşılamadığı insan hakemlerce puanlanmadı. Tarayıcı ayrıca soruda açıkça belirtilen parite veya tarihle seçili kayıt çeliştiğinde uyarı verir. Bu arayüz kontrolü sınıflandırma puanına dahil edilmedi. Sorular proje için hazırlanmıştır. Sonuçlar farklı kişilerden toplanmış bağımsız kullanıcı sorularına genellenemez. Aynı sınıf içindeki ifade aileleri arasında ortak alan terimleri vardır. MiniLM karşılaştırması seçilen kodlayıcı, sabit sınıf merkezi yöntemi ve bu veri bölmesiyle sınırlıdır. İnsan okuyucuların anlama süresi, uzmanların anlatım tercihleri ve bir yatırım stratejisinin getirisi ölçülmedi. İleri bir çalışma, gerçek kullanıcı sorularında çoklu niyetleri ve geçmiş tarih göndermelerini ayrı etiketleyebilir.


### Yeniden üretim ve katkı beyanı

Demo, tek HTML dosyası olarak çevrimdışı açılır. Python 3.10 veya üzeriyle run.py çalıştırıldığında arşivdeki fiyatlar ve Türkçe sorular üzerinden deney yeniden üretilir. MiniLM karşılaştırmasında paketteki sabit vektörler kullanılır. Bu vektörleri sıfırdan çıkarmak isteyenler için kodlayıcı sürümü, bağımlılıkları ve dosya özetleri README’de verilmiştir. Kodlama, deney kümesinin hazırlanması ve yazımda üretken yapay zekâ desteği kullanılmıştır.


## Kaynakça

[1] Albert Gatt ve Emiel Krahmer, “Survey of the State of the Art in Natural Language Generation: Core Tasks, Applications and Evaluation,” Journal of Artificial Intelligence Research 61 (2018): 65–170. [NLG araştırma incelemesi](https://doi.org/10.1613/jair.5477)

[4] Binance, “Binance Public Data,” SPOT/Klines veri biçimi ve zaman damgası açıklaması, erişim 2 Aralık 2026. [Binance veri belgeleri](https://github.com/binance/binance-public-data)

[7] Stefan Larson vd., “An Evaluation Dataset for Intent Classification and Out-of-Scope Prediction,” EMNLP-IJCNLP (2019), 1311–1316. [Niyet ve kapsam dışı sorgular](https://aclanthology.org/D19-1131/)

[6] Fidelity Investments, “Moving Average Convergence/Divergence (MACD),” Technical Indicator Guide, erişim 2 Aralık 2026. [MACD gösterge kılavuzu](https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/macd)

[5] Fidelity Investments, “Relative Strength Index (RSI),” Technical Indicator Guide, erişim 2 Aralık 2026. [RSI gösterge kılavuzu](https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/RSI)

[8] Christopher D. Manning, Prabhakar Raghavan ve Hinrich Schütze, Introduction to Information Retrieval (Cambridge University Press, 2008), bölüm 6.2. [Terim ağırlıklandırması](https://nlp.stanford.edu/IR-book/information-retrieval-book.html)

[9] Sentence Transformers, “paraphrase-multilingual-MiniLM-L12-v2,” model kartı ve ONNX sürümü e8f8c211. [MiniLM model kartı](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42)

[2] Sam Wiseman, Stuart M. Shieber ve Alexander M. Rush, “Challenges in Data-to-Document Generation,” EMNLP (2017): 2253–2263. [Veriden belgeye üretim](https://aclanthology.org/D17-1239/)

[3] Bhuwan Dhingra, Manaal Faruqui, Ankur Parikh, Ming-Wei Chang, Dipanjan Das ve William W. Cohen, “Handling Divergent Reference Texts when Evaluating Table-to-Text Generation,” ACL (2019): 4884–4895. [Tablodan metne değerlendirme](https://aclanthology.org/P19-1483/)
