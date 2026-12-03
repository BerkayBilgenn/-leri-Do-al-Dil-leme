# Türkçe soru kümesi

Bu küme, seçili kripto para paritesinin tamamlanmış son günlük mumuna ilişkin bir soruyu uygun yanıt türüne yönlendirmeyi ölçer. 352 Türkçe soru bu proje için üretken yapay zekâ ile yazıldı. Veri üretiminde katılımcılardan soru toplanmadı ve gerçek kullanıcı kayıtları kullanılmadı. Soru yazımı, etiketleme ve bölüm ataması sırasında sınıflandırıcı kodu, tahminleri ve başarı ölçümleri incelenmedi.

## Etiketler

| Etiket | Sorunun istediği bilgi |
| --- | --- |
| `kapanis` | Son günün kapanış fiyatı veya önceki kapanışa göre yüzde değişimi. |
| `rsi` | RSI değeri, bulunduğu bölge veya önceki güne göre artış ya da azalış. |
| `macd` | MACD çizgisinin sinyal çizgisine göre konumu, histogramın işareti veya değerinin düne göre değişimi. |
| `ortalama` | 20 ve 50 günlük basit hareketli ortalamaların birbirine göre konumu veya kapanışın 20 günlük ortalamaya göre yeri. |
| `kesisim` | Son günlük barda MACD ile sinyalinin veya 20 ile 50 günlük ortalamaların yeni bir kesişim oluşturup oluşturmadığı ve olayın yönü. |
| `uyum` | MACD ile sinyalinden okunan yönün, 20 ve 50 günlük ortalamaların sıralanışından okunan yönle örtüşmesi. |
| `ozet` | Günlük fiyat ve göstergeler hakkında genel teknik değerlendirme. |
| `kapsam_disi` | Örneğin tahmin, işlem talimatı, geçmiş tarih, gün içi veri, haber, başka bir gösterge veya birden fazla varlığın karşılaştırılması. |

## Bölümler ve kullanım

Her ifade ailesi, aynı talebi benzer bir dilsel yaklaşımla soran dört ayrı cümle içerir. Aile bütün olarak tek bir bölüme atanır. Dosyadaki `split` değerleri sabittir. Geliştirme ve test bölümleri, eğitimden ayrı ifade aileleri içerir.

| Bölüm | Niyet başına aile | Niyet başına soru | Toplam aile | Toplam soru |
| --- | ---: | ---: | ---: | ---: |
| `train` | 6 | 24 | 48 | 192 |
| `dev` | 2 | 8 | 16 | 64 |
| `test` | 3 | 12 | 24 | 96 |
| Toplam | 11 | 44 | 88 | 352 |

UTF-8 kodlu, sekmeyle ayrılmış `sorular.tsv` dosyasında modelin metin girdisi `question`, hedefi `intent` alanıdır. `id` soru kimliği, `family` aile kimliğidir. Ölçülen başarı, dengeli ve proje için yazılmış bu örneklemdeki ifade çeşitliliğiyle sınırlıdır.

## Tekrar denetimi

Denetim Türkçe büyük/küçük harf farklarını, aksanları ve noktalama farklarını gidererek 352 benzersiz soru buldu. Olası yakın tekrarlar için 61.776 soru çiftinin tamamı tarandı. Normalleştirilmiş karakter dizilerinde Python `difflib.SequenceMatcher` oranı en az 0,85 veya sözcük kümelerinin Jaccard benzerliği en az 0,70 olan çift sayısı sıfırdı. Bölümler arasında ortak aile sayısı da sıfırdı.

Dondurulan TSV dosyasının SHA-256 özeti `f9ad14bf7eab09ab72fb34695ad0ee8ef1a890d6d73b39e859cef4bc2e0d5dd6`.
