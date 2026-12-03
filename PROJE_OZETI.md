# Gösterge Anlatıcısı

**Araştırma sorusu**  
Türkçe bir soru, doğru gösterge ilişkisine yönlendirilebilir mi ve bu ilişki kaynak değerlerden denetlenebilen bir cümleye dönüştürülebilir mi?

**Örnek**  
5 Ocak 2025, BTC/USDT. Kesişim sorusuna verilen yanıt şu şekildedir.

> Bu kapanışta MACD sinyal çizgisinin üzerine çıkarken 20 günlük ortalama 50 günlük ortalamanın altına indi.

Bir kesişim sorusu, iki işlem gününün karşılaştırılmasını gerektirir. `demo.html` içindeki **Çift kesişim örneğini aç** düğmesi bu kaydı gösterir. Önceki günün ve seçili günün değerleri yanıtın altında yer alır.

**Deney**  
Gerçek piyasa serisinde 1.095 parite-gün; ayrı bir soru deneyinde proje için hazırlanmış 352 Türkçe soru kullanıldı. İfade aileleri eğitim, geliştirme ve test bölümleri arasında ayrıldı. Dört yönlendirme yöntemi aynı 96 test sorusuyla karşılaştırıldı. Geliştirme puanıyla seçilen **Sözcük + karakter TF-IDF** tarayıcı modeli 79/96 doğru karar ve 0,791 makro F1 elde etti. Kapsam dışındaki 12 soruda 10 yanlış kabul görüldü.

**Yorum**  
Olay odaklı raporlar 103 MACD ve 20 hareketli ortalama kesişimini aktardı. Kontrollü bir cümlenin olgusal doğruluğu ve soruya doğru türde yanıt verilmesi ayrı ayrı değerlendirildi. İnsan okuyucuların metni nasıl anladığı ayrıca araştırılmalıdır.

**İnceleme**  
Makale yöntem, hata örnekleri ve sınırları içerir. Soru bazında kararları `results/soru_tahminleri.jsonl` dosyasında, günlük referansları `results/records.jsonl` dosyasında bulabilirsiniz.
