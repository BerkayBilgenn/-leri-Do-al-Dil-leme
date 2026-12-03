# Türkçe soru deneyi

**Birim.** Bir gözlem, seçili parite ve gün için yazılmış bir Türkçe sorudur.
Yedi içerik türü ve bir kapsam dışı sınıfı vardır. Soru etiketleri ile fiyat
günleri iki farklı gözlem birimidir. Soru kümesi bu proje için oluşturulur.

**Bölme.** Her sınıfta eğitim için 6, geliştirme için 2, test için 3 ifade
ailesi ayrılır. Her ailede 4 soru vardır. Aynı aile yalnızca bir bölümdedir.
Sözlük, belge sıklıkları ve sınıflandırıcı katsayıları sadece eğitimden gelir.
Hangi öğrenilmiş modelin demoya gireceği ve ret eşiği geliştirmede belirlenir.
Test etiketleri model ve eşik seçiminde kullanılmaz.

**Karşılaştırma.** Sabit anahtar sözcük kuralları, sözcük düzeyinde TF-IDF ile
çok sınıflı lojistik regresyon ve aynı modele sözcük içi 3–5 karakter dizileri
ekleyen sürüm karşılaştırılır. Her yöntemde aynı açık kapsam kontrolü uygulanır.
Hedef fonksiyon ortalama çapraz entropi ve L2 cezasıdır (λ=0,001).
Katsayılar sıfırdan başlatılır. Tam yığın gradyan inişi 72 adım, adım boyu 8
ile çalışır. Sözcük ve karakter blokları ayrı ayrı L2 normuna getirilir,
mevcut bloklara eşit ağırlık verilir. Sözcük ve ikililer en az bir,
karakter dizileri en az iki eğitim sorusunda bulunmalıdır.

**Model seçimi.** En yüksek sınıf skoruna uygulanacak ret eşiği 0 ve
0,20–0,60 arasında 0,05 aralıklarla denenir. Geliştirme makro F1 eşitse
daha az kapsam dışı soruyu kabul eden, bu da eşitse daha küçük eşik
seçilir. İki öğrenilmiş modelin geliştirme makro F1'i aynıysa yalnız sözcük
kullanan model demoya alınır. Modeller testten sonra yeniden eğitilmez.

**Ölçüm.** Testte doğruluk, sekiz sınıfın makro F1'i, sınıf bazında
kesinlik/duyarlılık, karışıklık matrisi ve kapsam dışı isteklerin yanlış
kabulü raporlanır. Eşleştirilmiş yazım deneyinde aynı test soruları Türkçe
harflerden ASCII'ye aktarılır ve mümkünse en uzun sözcüğün ortasına yakın iki
farklı iç harfi yer değiştirir. Bu sürümler ek bağımsız gözlem sayılmaz.
Karma ve sözcük modellerinin temiz test makro F1 farkı için sınıf içinde
ifade ailesi yeniden örnekleyen 2.000 eşleştirilmiş bootstrap tekrarı kullanılır.
Yüzdelik aralık, bu küçük tasarlanmış kümedeki belirsizliği gösterir.

**Yanıt deneyi.** Sorular, sabit bir tohumla parite ve güne atanır. Bir
kapsam içi sorunun başarılı olması için doğru yanıt türüne yönlendirme ve
gösterilen metindeki bilgilerin bağımsız hesapla uyuşması gerekir. Kapsam
dışı soruda doğru ret ayrı sayılır. Aynı metin denetimi yedi yanıt türü
için tüm değerlendirme günlerine de uygulanır.

**Anlamsal karşılaştırıcı.** Test sonuçları açılmadan belirlenen ek araştırma
koşulu, dondurulmuş çok dilli MiniLM kodlayıcısını kullanır. Birim normlu
384 boyutlu vektörlerin sınıf merkezleri yalnız eğitim sorularından öğrenilir.
Kosinüs skorlarına 12 katsayısıyla softmax uygulanır. Ret eşiği aynı geliştirme
ızgarasından seçilir. Tarayıcıdaki model seçiminde yalnız taşınabilir iki
doğrusal aday yer alır. MiniLM, paketlenmiş soru vektörleri üzerinden ayrıca
değerlendirilir. Yeni cümleleri kodlamak için sabit ONNX ağırlıkları gerekir.
