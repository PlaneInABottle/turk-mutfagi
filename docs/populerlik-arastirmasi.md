# Popülerlik araştırması — hangi yemekler, neden?

Bu dosya, `docs/populer-yemekler.md` listesinin hangi popülerlik sinyallerine göre seçildiğini açıklar. Amaç "en doğru" tek bir sıralama iddia etmek değil; farklı kaynakları birleştirip **günlük hayatta sık karşılaşılan ortalama bir Türk mutfağı + fast food seti** kurmak.

## Kullanılan kaynaklar

### 1. TasteAtlas — Türkiye'nin en iyi yemekleri (2025/2026)

TasteAtlas, kullanıcı oyları ve doğrulanmış restoran yorumlarıyla bir sıralama yapıyor. 2025/2026 listesinde öne çıkan Türk yemekleri:

- Beyran Çorbası
- Antakya Künefesi
- Cağ Kebap
- Afyon Sucuğu
- Piliç Topkapı
- Hünkar Beğendi
- Mercimek Çorbası
- Lahmacun
- Kazandibi
- Mantı
- Tantuni
- Etli Ekmek
- Çökertme Kebabı
- İskender Kebap
- Adana Kebap
- Kuzu Şiş
- Islama Köfte

Kaynaklar:
- https://www.tasteatlas.com/best-rated-dishes-in-turkey
- https://www.dailysabah.com/life/food/tasteatlas-ranks-10-best-turkish-dishes-in-world-for-2026

**Sınır:** TasteAtlas küresel kullanıcı oylarına dayanır; Türkiye'deki günlük yemek alışkanlıklarının birebir temsili değildir. Turistik ve restoran odaklı yemekleri öne çıkarabilir.

### 2. Yemeksepeti — en çok sipariş edilenler (2024/2025)

Yemeksepeti verilerine göre 2025'te Türkiye'de en çok sipariş edilen yemek **tavuk döner dürüm** oldu. 2024 listesinde:

- Tavuk döner dürüm
- Burger
- Lahmacun
- Pizza
- Çiğ köfte

Tatlılarda:
- Waffle
- Baklava
- Profiterol
- Sütlaç
- Sufle

Kaynaklar:
- https://t24.com.tr/foto-haber/2025-te-en-cok-siparis-edilen-yiyecekler-belli-oldu-hangi-yemekler-listeye-girmeye-hak-kazandi,40774
- https://onedio.com/haber/biz-doner-ulkesiyiz-turkiye-de-2024-te-en-cok-siparis-edilen-yemekler-belli-oldu-1266029

**Sınır:** Bu bir paket servis/sipariş listesidir; evde yapılan yemekleri değil, sipariş edilenleri yansıtır. Burger, pizza ve waffle artık **fast food** kategorisinde marka bazlı custom food olarak eklendi; global fast food zincirlerinin tamamı değil, en bilinen/temsili ürünler alındı.

### 3. Google Trends 2024 — en çok aranan tarifler

Lezzet.com.tr'nin Google Trends derlemesinde 2024'te en çok aranan yemekler arasında lahmacun, mantı, kebap çeşitleri ve tatlılar yer aldı.

Kaynak:
- https://www.lezzet.com.tr/lezzetten-haberler/2024-turkiyede-en-cok-aranan-yemekler

**Sınır:** Arama hacmi, yeme sıklığı değildir; merak edilen tarifleri öne çıkarır.

### 4. HSGM 2020 Toplu Beslenme Rehberi — ortalama porsiyonlar

Hünkar Beğendi ve İskender Kebap için HSGM 2020 Toplu Beslenme Rehberi Ek 6 temel alındı; Hünkar Beğendi ev usulü daha zengin (daha fazla et/süt/peynir) bir versiyon olarak uyarlandı. Rehber, 433 standart Türk yemeği için porsiyon başına malzeme listesi veriyor.

- Yerel çalışma kopyası: `/tmp/opencode/research/tuber/toplu-beslenme.pdf`
- Metin: `/tmp/opencode/research/tuber/toplu-beslenme.txt`

### 5. Zincir ürünleri — resmi menü ve besin tabloları

Fast food ürünleri marka bazlı custom food olarak eklendi. Kaynaklar:

- **McDonald's Türkiye:** resmi enerji ve besin öğeleri PDF'i. Big Mac, McChicken, Cheeseburger, Double Cheeseburger, Chicken McNuggets, orta boy patates ve McFlurry Oreo buradan alındı.
  - https://www.mcdonalds.com.tr/Files/Kampanyalar/7cf28b0f-386b-4141-8aa0-26a927ed8485-enerji-ve-besin-ogeleri-a3-dikey-5-6-.pdf
- **Burger King Türkiye:** resmi besin değerleri sayfası. Whopper, Whopper Jr., Big King, Chicken Royale ve orta boy patates buradan alındı; sayfa gramaj vermediği için porsiyon gramajları tahminidir.
  - https://www.burgerking.com.tr/besin-degerleri
- **KFC / Popeyes / Domino's:** Türkiye resmi tabloları kolay erişilebilir olmadığı için FatSecret ve yaygın menü verileri kullanıldı; değerler yaklaşıktır.
- **Kova Waffle:** markanın standart porsiyonda ~80 g Belçika çikolatası kullandığı bilgisi + waffle/meyve ortalamasıyla tahmini değer. Resmi besin tablosu değildir.
- **Fried Meister:** Sweet Chili burger menüde **770 kcal**; Meister Mix Menü ise **1450 kcal**. Burger 150 g kızarmış tavuk, brioche ve soslardan oluşuyor. Porsiyon gramajı ve makrolar tahmini; menü fotoğrafı ve Yemeksepeti listesiyle doğrulandı.

Ayrıntılı tablo ve sınırlar: [`docs/fast-food.md`](fast-food.md).

## Bu araştırmadan çıkan Türk mutfağı eklemeleri

Türk mutfağı 50 tarifken şu 10 yemek eklendi:

| Yemek | Gerekçe |
|---|---|
| Tavuk Döner Dürüm | Yemeksepeti 2025'te 1 numara |
| Adana Kebap | TasteAtlas listesi + kebap siparişlerinde üst sıra |
| İskender Kebap | TasteAtlas listesi + HSGM temel alınarak |
| Tantuni | TasteAtlas listesi + sokak yemeği |
| Hünkar Beğendi | TasteAtlas ilk 10 + HSGM temel alınarak ev usulü |
| Beyti Kebap | TasteAtlas listesi |
| Çökertme Kebabı | TasteAtlas 2025'te dünyanın en iyi 7. yemeği |
| Kazandibi | TasteAtlas tatlı listesi + HSGM menüleri |
| Etli Ekmek | TasteAtlas listesi + Konya usulü |
| Piliç Topkapı | TasteAtlas listesi + HSGM menüleri |

## Fast food eklemeleri

| Ürün | Gerekçe |
|---|---|
| McDonald's Big Mac, McChicken, Cheeseburger, Double Cheeseburger | Türkiye'nin en bilinen burger zinciri; resmi değerler |
| McDonald's Chicken McNuggets, orta patates, McFlurry Oreo | Menünün en çok bilinen yan ürünleri |
| Burger King Whopper, Whopper Jr., Big King, Chicken Royale, orta patates | En bilinen BK ürünleri; resmi değerler |
| KFC Zinger Burger, Hot Wings (6'lı) | Türkiye'de popüler tavuk zinciri |
| Popeyes Chicken Sandwich | Popüler tavuk sandwich |
| Domino's Karışık Pizza (1 dilim) | En bilinen pizza zincirlerinden biri |
| Kova Waffle (çikolatalı-meyveli) | Kullanıcının özellikle istediği tatlı |
| Fried Meister Sweet Chili Burger | Kullanıcının yediği ürün; menüde 770 kcal |
| Fried Meister Mix Menü (Sweet Chili burger) | Kullanıcının yediği menü; menüde 1450 kcal |

## Ortalama tarif yaklaşımı

- Restoran porsiyonu değil, **ev usulü ortalama** hedeflendi.
- HSGM'nin standart gramajları (Hünkar Beğendi, İskender Kebap) temel alındı; Hünkar Beğendi ev usulü daha zengin bir versiyona uyarlandı.
- Diğerlerinde popüler tarif sitelerindeki yaygın oranlar karşılaştırılıp tek bir makul ortalama seçildi. Örnek kaynaklar:
  - Adana kebap: https://diolivo.com.tr/adana-kebap-tarifi
  - Tavuk döner dürüm: https://www.diyetkolik.com/yemek-tarifi/tavuk-doner-durum
  - Tantuni: https://hurriyet.com.tr/lezizz/et-tantuni-tarifi-43037766
  - Beyti kebap: https://market.amasyaeturunleri.com.tr/tarif/ev-usulu-beyti-kebap-tarifi
  - Çökertme kebabı: https://www.hurriyet.com.tr/lezizz/cokertme-kebabi-bodrum-kebabi-nasil-yapilir-malzemeleriyle-cokertme-kebabi-tarifi-41579305
  - Kazandibi: https://hayfene.com/blog/kazandibi-tarifi--nasil-yapilir
  - Etli ekmek: https://yemek.com/tarif/etli-ekmek
  - Piliç Topkapı: https://hurriyet.com.tr/lezizz/pilic-topkapi-tarifi-43055853
- Tariflerde baharatların bir kısmı (pul biber, kimyon, sumak, karabiber) besin değeri katkısı çok küçük olduğu için listeye alınmadı; istenirse tarif açıklamasına eklenebilir.
- Pilav, çorba, hamur işi gibi yemeklerde pişmiş ağırlık ayrıca verildi; böylece 100 g değeri malzeme toplamından değil, pişmiş porsiyondan hesaplanıyor.

## Neden bazı popüler yemekler yok?

- **Beyran, Cağ Kebap, Islama Köfte:** TasteAtlas'ta popüler ama kuzu eti/özel pişirme ve daha fazla malzeme verisi gerektiriyor. Sıradaki adaylar arasında.
- **Kuzu bel / sırt / kol / but, dana bonfile / kontrfile / pirzola:** Kesim bazlı kayıtlar; kullanıcı bunları istemiyor.
- **Aynı zincirin tüm menüsü:** Her ürünü değil, en bilinen/temsili ürünleri ekleniyor. Menü değişince güncellenmesi gerekir.
- **Aynı yemeğin onlarca varyantı:** Tek kanonik kayıt ilkesi gereği eklenmiyor.

## Sonuç

Set artık **61 custom food + 62 tarif = 123 kayıt**. Bu, 150 kayıt sınırının altında ve hem ev yemeklerini, hem dışarıda en çok karşılaşılan Türk yemeklerini, hem de popüler fast food ürünlerini kapsıyor. Yeni ekleme yapılacaksa önce popülerlik sinyaline, sonra "gerçekten farklı bir ürün mü?" sorusuna bakılmalı.