# Fast food ve zincir ürünleri

Bu dosya, Türk mutfağı setine eklenen popüler fast food / zincir ürünlerini ve veri kaynaklarını açıklar. Bu ürünler **tarif** olarak değil, **custom food** olarak eklenir: çünkü menü ürününün porsiyonu ve besin değeri sabittir; malzeme listesinden yeniden hesaplamak markanın gerçek ürününü yansıtmaz.

## Neden custom food?

- Big Mac, Whopper, Zinger gibi ürünler standart menü ürünleridir; porsiyon başına kalori/makro doğrudan kullanılır.
- OLT'de custom food, tarif gibi malzemelerden hesaplanmaz; senin girdiğin 100 g değerleri sabittir.
- Böylece "1 adet Big Mac" dediğinde markanın resmi porsiyon değerini alırsın.
- Aynı ürünün küçük/orta/büyük boyu gerçekten farklı porsiyonlardır; gerekiyorsa ayrı kayıt olur. Bu, "aynı yemeğin 50 varyantı" değildir.

## Eklenen ürünler

| Ürün | Porsiyon | kcal | Protein | Karb | Yağ | Kaynak |
|---|---:|---:|---:|---:|---:|---|
| McDonald's Big Mac | 218 g | 494 | 27,8 | 44,3 | 23,8 | McDonald's Türkiye resmi |
| McDonald's McChicken | 170 g | 360 | 17,5 | 53,5 | 10,0 | McDonald's Türkiye resmi |
| McDonald's Cheeseburger | 111 g | 287 | 16,3 | 30,9 | 11,3 | McDonald's Türkiye resmi |
| McDonald's Double Cheeseburger | 158 g | 422 | 28,0 | 32,0 | 20,8 | McDonald's Türkiye resmi |
| McDonald's Chicken McNuggets (6'lı) | 94 g | 220 | 19,3 | 14,1 | 10,3 | McDonald's Türkiye resmi |
| McDonald's Patates Kızartması (Orta Boy) | 97 g | 310 | 4,1 | 44,1 | 13,6 | McDonald's Türkiye resmi |
| McDonald's McFlurry Oreo | 168 g | 271 | 7,9 | 38,9 | 9,3 | McDonald's Türkiye resmi |
| Burger King Whopper | 270 g | 765 | 30,4 | 58,1 | 65,7 | Burger King Türkiye resmi |
| Burger King Whopper Jr. | 160 g | 332 | 10,7 | 34,1 | 24,8 | Burger King Türkiye resmi |
| Burger King Big King | 220 g | 601 | 28,7 | 43,6 | 47,2 | Burger King Türkiye resmi |
| Burger King Chicken Royale | 200 g | 595 | 21,5 | 45,3 | 41,6 | Burger King Türkiye resmi |
| Burger King Patates (Orta Boy) | 110 g | 335 | 3,8 | 46,9 | 14,7 | Burger King Türkiye resmi |
| KFC Zinger Burger | 200 g | 440 | 25,0 | 41,0 | 20,0 | KFC Türkiye / FatSecret (yaklaşık) |
| KFC Hot Wings (6'lı) | 180 g | 472 | 27,0 | 18,0 | 33,0 | KFC Türkiye / FatSecret (yaklaşık) |
| Popeyes Chicken Sandwich | 220 g | 700 | 28,0 | 50,0 | 42,0 | Popeyes (yaklaşık) |
| Domino's Karışık Pizza (1 dilim, orta boy) | 150 g | 260 | 6,5 | 41,0 | 11,5 | Domino's Türkiye / FatSecret |
| Kova Waffle (çikolatalı-meyveli) | 350 g | 980 | 17,5 | 122,5 | 45,5 | Tahmini ortalama |
| Fried Meister Sweet Chili Burger | 300 g | 770 | 40,8 | 63,0 | 39,9 | Fried Meister menü (770 kcal); makrolar tahmini |
| Fried Meister Mix Menü (Sweet Chili burger) | 650 g | 1450 | 62,4 | 126,8 | 78,0 | Fried Meister Mix Menü (1450 kcal); makrolar tahmini |

## Kaynaklar ve güvenilirlik

### McDonald's Türkiye

Resmi enerji ve besin öğeleri PDF'i kullanıldı. Değerler 100 g ve porsiyon başına resmi tablodan alındı; porsiyon gramajı, porsiyon kcal / 100 g kcal oranından hesaplandı.

- https://www.mcdonalds.com.tr/Files/Kampanyalar/7cf28b0f-386b-4141-8aa0-26a927ed8485-enerji-ve-besin-ogeleri-a3-dikey-5-6-.pdf

### Burger King Türkiye

Resmi besin değerleri sayfasındaki porsiyon başına değerler kullanıldı. Sayfa gramaj vermediği için porsiyon gramajları **tahminidir** (Whopper ~270 g, Whopper Jr. ~160 g, Big King ~220 g, Chicken Royale ~200 g, orta patates ~110 g). 100 g değerleri bu tahmini gramajlara göre hesaplandı; 1 porsiyon kaydı resmi kcal değerini verir.

- https://www.burgerking.com.tr/besin-degerleri

### KFC, Popeyes, Domino's

Türkiye resmi menü besin tabloları kolay erişilebilir olmadığı için FatSecret Türkiye ve yaygın menü verileri kullanıldı. Bu değerler **yaklaşık**tır; ürün tarifi ve porsiyonu değişebilir.

### Kova Waffle

Markanın standart porsiyonunda yaklaşık 80 g Belçika çikolatası kullandığı belirtiliyor. Waffle tabanı + çikolata + meyve için ortalama bir tahmin kullanıldı: 350 g porsiyon, ~980 kcal. Bu **resmi bir değer değildir**; markaya, seçilen sosa ve meyveye göre değişir.

### Fried Meister

Menü fotoğrafındaki **Sweet Chili** burger: 150 g kızarmış Meister tavuğu, sweet chili sos, Alman turşusu, iceberg, Meister dip sos, brioche, sour cream sos. Menüde **770 kcal** yazıyor; porsiyon gramajı (**~300 g**) ve makrolar **tahmini**. Patates/içecek dahil değil.

- Marka: Fried Meister (İstanbul; Yemeksepeti'nde "Fried Meister" olarak listeli).
- Fiyat: 335 ₺ (Aralık 2026 menüsü).
- 100 g değerleri, 770 kcal / 300 g üzerinden hesaplandı; makrolar 4/9/4 dengesine göre tahmin edildi.

**Meister Mix Menü:** 1 adet 150 g tavuk burger (Sweet Chili seçildi), 2 tenders, 2 soğan halkası, 2 baharatlı patates kızartması; menüde **1450 kcal** yazıyor. Porsiyon **~650 g** tahmini; içecek dahil değil. Makrolar tahmini. Fiyat: 419 ₺ (Aralık 2026 menüsü).

## Sınırlar

- Zincir menüleri ve tarifleri zamanla değişir; kesin değer için resmi marka tablosuna bakılmalı.
- Burger King gramajları tahminidir; 100 g değerleri bundan etkilenir. 1 porsiyon kcal değeri resmi tabloya dayanır.
- KFC, Popeyes ve Domino's değerleri yaklaşıktır.
- Kova Waffle tahminidir; resmi besin tablosu değildir.
- Fried Meister Sweet Chili Burger ve Mix Menü: menüde sadece kcal var; gramaj ve makrolar tahminidir.
- Bu ürünler tarif değildir; malzemelerine ayırmak için tarif oluşturman gerekir.