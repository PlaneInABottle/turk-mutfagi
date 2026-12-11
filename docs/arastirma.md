# Araştırma: Türk yemekleri için sade veri kaynakları

Tarih: 2026-12-06. Soru: OpenNutriTracker'a "kuzunun beli" gibi aşırı detaylı kayıtlar yerine, günlük hayatta yediğimiz popüler Türk yemeklerini sade isimlerle eklemek için hangi kaynaklar var? Hazır bir liste var mı, yoksa kendimiz mi kurmalıyız?

## Kısa sonuç

Hazır ve doğrudan içe aktarılabilir, açık lisanslı, sade bir "Türk yemekleri 100 g başına kalori" veritabanı **yok**. En sağlam yol:

1. **HSGM 2020 Toplu Beslenme Rehberi Ek 6** → 433 standart Türk yemeğinin porsiyon başına resmî malzeme gramajları.
2. **TürKomp** → bu malzemelerin 100 g başına besin değerleri.
3. **TÜBER 2022** → standart porsiyon ölçüleri (pilav 90-110 g, makarna 75 g vb.).
4. **USDA FDC** → TürKomp'ta olmayan pişmiş temel besinler (haşlanmış pirinç, yumurta, tavuk göğsü).
5. Kendi tarif tanımlarımız + build script → OLT'nin istediği CSV.

Bu, "hazır listeden 645 kayıt indirmek"ten daha az iş değil ama **sonuç kontrol edilebilir ve sade**: 100-150 kayıt günlük hayatın çoğunu kapsar.

## Kaynak kaynak değerlendirme

### 1. TürKomp — Ulusal Gıda Kompozisyon Veri Tabanı

- **Ne:** TÜBİTAK MAM / Tarım ve Orman Bakanlığı; 645 gıda, ~63.000 değer, 100 besin ögesi. Türkiye'de üretilen/tüketilen işlenmiş ve işlenmemiş gıdaların analitik değerleri.
- **Kapsam:** Çok geniş ama çok detaylı: "Kuzu eti, bel", "Kuzu eti, but", "Pirinç, Osmancık" gibi kesim/çeşit bazlı kayıtlar. Bu yüzden doğrudan import "kafa karıştırıcı" olur.
- **Lisans:** Web'den arama ücretsiz; kişisel kullanım ücretsiz. Ticari kullanım/yeniden dağıtım Bursa Gıda ve Yem Kontrol Merkez Enstitüsü sözleşmesine bağlı. Public API/bulk export yok; biz sayfaları crawl ederek çıkardık.
- **Bu projede:** **Malzeme kaynağı.** Tariflerdeki pirinç, tereyağı, mercimek, soğan, salça vb. 100 g değerleri TürKomp'tan.
- **Not:** Değerler çiğ gıda içindir; pişmiş yemek için su/pişme kaybı ayrıca modellenmeli. Bu yüzden tariflerde `cooked_weight_g` var.

### 2. HSGM 2020 — Toplu Beslenme Sistemleri için Ulusal Menü Planlama ve Uygulama Rehberi

- **Ne:** T.C. Sağlık Bakanlığı Halk Sağlığı Genel Müdürlüğü, 2020, 540 sayfa. Kurum mutfakları için menü planlama, standart tarifeler, gramajlar.
- **Kritik ek:** **Ek 6. Standart Gramaj Listesi** — yüzlerce yemeğin **porsiyon başına** malzeme gramajı. Örnek:
  - Şehriyeli Pirinç Pilavı: pirinç 60 g, şehriye 10 g, tuz 0,5 g, yağ 10 g.
  - Mercimek Çorba: mercimek 20 g, un 5 g, yağ 5 g, salça 5 g, limon 1/4, tuz 0,5 g.
  - Menemen, kuru fasulye, nohut, tavuk sote, karnıyarık, musakka, börekler, tatlılar…
- **Lisans:** Kamuya açık resmî rehber; kaynak göstererek kullanılabilir. Ticari yeniden dağıtımda yine kurum politikasını kontrol etmek gerekir.
- **Bu projede:** **Tariflerin omurgası.** Porsiyon başına gramajlar buradan; biz pişmiş ağırlık ve porsiyon sayısını ekliyoruz.
- **URL:** `https://hsgm.saglik.gov.tr/depo/birimler/saglikli-beslenme-ve-hareketli-hayat-db/Dokumanlar/Rehberler/Toplu_Beslenme_Sistemleri_Kapak.pdf`

### 3. TÜBER 2022 — Türkiye Beslenme Rehberi

- **Ne:** Sağlık Bakanlığı'nın beslenme rehberi. Standart porsiyon ölçüleri ve miktarları var.
- **Örnek porsiyonlar:** 1 standart porsiyon pirinç/bulgur pilavı = 1 silme orta kepçe = **90-110 g** (garnitür); 1 standart porsiyon makarna = **75 g**; 1 standart porsiyon pişmiş sebze = 2 silme kepçe.
- **Lisans:** Kamuya açık; kaynak gösterilerek kullanılabilir.
- **Bu projede:** Porsiyon tanımları. Örneğin pilav tarifinde 190 g pişmiş ağırlığı 2 porsiyona böldük (~95 g/porsiyon).
- **URL:** `https://www.saglik.gov.tr/Eklenti/10915/0/tuber-turkiye-beslenme-rehberipdf.pdf`

### 4. TBSA 2019 — Türkiye Beslenme ve Sağlık Araştırması

- **Ne:** ~13.000 kişilik ulusal besin tüketim araştırması. Hangi besinlerin ne sıklıkla tüketildiği.
- **Lisans:** Kamuya açık rapor.
- **Bu projede:** Popülerlik sıralamasını doğrulamak için opsiyonel. "En çok tüketilen" listesi için Lezzet/TasteAtlas gibi editöryel listelerle birlikte kullanılabilir.
- **URL:** `https://hsgm.saglik.gov.tr/depo/birimler/saglikli-beslenme-ve-hareketli-hayat-db/Dokumanlar/Kitaplar/TBSA_2019.pdf` (rapordan özet sayfalar da var)

### 5. USDA FoodData Central (FDC)

- **Ne:** ABD Tarım Bakanlığı'nın besin veritabanı. Foundation, SR Legacy, FNDDS Survey, Branded setleri.
- **Lisans:** CC0 (kamu malı).
- **Bu projede:** TürKomp'ta olmayan **pişmiş temel besinler**: haşlanmış pirinç (130 kcal/100 g), haşlanmış yumurta (155), pişmiş tavuk göğsü (165), pişmiş kıyma (250), haşlanmış mercimek/nohut/kuru fasulye.
- **Dikkat:** FDC "SR Legacy" jenerik ama ABD adlandırmalı; Türk yemeği aramasında gürültü yapar. OLT'de kapatılabilir (bkz. `docs/opennutritracker.md`).

### 6. Open Food Facts (OFF)

- **Ne:** Açık, kitle kaynaklı paketli ürün veritabanı. Türkiye'de ~12.000 ürün.
- **Lisans:** ODbL (açık veritabanı lisansı); paylaşım/atıf şartları var.
- **Güçlü:** Barkodlu paketli ürünler, market ürünleri.
- **Zayıf:** Geleneksel ev yemekleri. "Kavurma" 15, "kaşar" 53, "tarhana" 30 sonuç; "menemen" neredeyse yok. "Pirinç" aramasında Osmancık paketleri çıkmasının nedeni de bu.
- **Bu projede:** Kullanmıyoruz; OLT zaten OFF'u her zaman açık tutuyor.

### 7. Kaggle: "food recipe and dataset with nutritional values" (Mehmet Uslu)

- **Ne:** 685 Türk tarifi, 866 malzeme; malzemelerin 100 g başına kalori/protein/karbonhidrat/yağ değerleri. Veri yemek.com tariflerinden derlenmiş görünüyor (görseller `cdn.yemek.com`, tarif adları ve malzeme metinleri yemek.com formatında).
- **Lisans alanı:** "EU ODP Legal Notice" yazıyor; ancak içerik bir tarif sitesinden derlendiği için bu lisans beyanı güvenilir değil. Ticari kullanım/yeniden dağıtım için riskli.
- **Güçlü:** Popüler tarif adları ve malzeme listeleri; hangi yemeklerin gerçekten popüler olduğunu görmek için iyi bir keşif kaynağı.
- **Zayıf:** Miktarlar serbest metin ("1/2 su bardağı", "3-4 yemek kaşığı"); standart gramaj yok. Aynı tarif birden çok kez var. Bazı besin değerleri tutarsız (çiğ/pilavlık pirinç ayrımı karışık).
- **Bu projede:** Sadece **keşif/çapraz kontrol**; doğrudan import edilmedi.

### 8. Türk yemekleri görüntü veri setleri

- **TurkishFoods-25 / TurkishFoods-15 (Hugging Face), Turkish Cuisine Net, dietapp/turkish-food (Kaggle):** Çoğu **sadece fotoğraf sınıflandırma** için. Kalori/besin değeri yok veya çok sınırlı.
- **PC2FoodNet / turkish_food_analysis (GitHub):** 40 sınıflı görüntü veri seti ve makale; veri seti herkese açık değil, besin değerleri de sınırlı.
- **Turhan123/turkish-cuisine-vlm (Hugging Face):** 47 Türk yemeği için görsel-dil modeli. Model kartında yemek başına "tipik porsiyon" cevapları var ama bunlar el yazısı Q&A; yayınlanmış bir besin veri seti değil. Kaynak olarak kullanılamaz.
- **Sonuç:** Görüntü setleri "hangi yemekler popüler" sorusuna yarar; "100 g kaç kalori" sorusuna yaramaz.

### 9. Ticari/editoryel kalori tabloları

- **EVA.Insight, Kalorita, Bmag, optimed, besinvt** gibi siteler Türk yemekleri için porsiyon/100 g aralıkları veriyor.
- **Güçlü:** Hızlı çapraz kontrol; EVA.Insight özellikle HSGM 2020 + TürKomp metodolojisini açıkça anlatıyor.
- **Zayıf:** Çoğu ticari içerik; ham veri/bulk indirme yok; değerler aralık ve yuvarlanmış.
- **Bu projede:** Sadece karşılaştırma; birincil kaynak değil.

## Neden hazır liste yok?

- Resmî TürKomp var ama **çiğ malzeme** odaklı ve aşırı detaylı; "pişmiş pilav" gibi tüketime hazır kayıtlar yok.
- OFF paketli ürün odaklı; ev yemeklerini kapsamıyor.
- Akademik/görüntü veri setleri besin değeri içermiyor.
- Tarif siteleri veri zengin ama lisansı belirsiz, miktarları standart değil.
- Bu yüzden "resmî gramaj + resmî kompozisyon + hesaplama" en sağlam yol.

## Önerilen veri hattı

```
HSGM 2020 Ek 6 (porsiyon gramajları)
        +
TürKomp (malzeme 100 g değerleri)
        +
TÜBER 2022 (porsiyon ölçüleri)
        ↓
data/curated/recipes.csv  (satır = malzeme)
        ↓  scripts/build.py
dist/oltt-recipes.csv     (OLT tarif CSV'si)
dist/oltt-meals.csv       (temel custom food'lar)
```

## Lisans notları

- TürKomp verisini bu projede **kişisel kullanım** için tutuyoruz; repoyu herkese açık yayınlarsan TürKomp CSV'sini ve türetilmiş değerleri yeniden dağıtma; kaynak sayfası linki vermekle yetin.
- HSGM/TÜBER resmî metinleri kaynak göstererek kullan; ticari ürün yaparsan kurumdan görüş al.
- USDA FDC CC0; rahatça kullanılabilir.
- Kaggle yemek.com türevi veriyi doğrudan kopyalama; sadece "hangi yemekler popüler" listesi için ilham olarak kullan.
- OFF ODbL; OLT içinde zaten kullanılıyor; ayrı bir OFF dump'ı dağıtmayacağız.

## Bu araştırmanın pratik çıktısı

- `data/curated/recipes.csv`: 60 tarif, HSGM gramajları + TürKomp değerleri + pişmiş ağırlık.
- `data/curated/custom-foods.csv`: 60 custom food; TürKomp/USDA temel besinleri + McDonald's, Burger King, KFC, Popeyes, Domino's, Kova Waffle ve Fried Meister gibi zincir ürünleri.
- `data/reference/ingredients.csv`: 63 jenerik malzeme; kesim/çeşit varyantı yok.
- `docs/populer-yemekler.md`: 122 kayıt hazır; 5 aday daha var.
- `docs/fast-food.md`: zincir ürünleri, resmi/yaklaşık kaynaklar ve porsiyon notları.
- `docs/populerlik-arastirmasi.md`: TasteAtlas, Yemeksepeti ve Google Trends'e göre hangi yemeklerin seçildiği.

## İndirilen genel veriler (çalışma kopyaları)

Bunlar repoya dahil değil; sadece kaynak/doğrulama için tutuluyor:

- **TürKomp tam crawl:** `/tmp/opencode/turkomp/` — 645 HTML sayfası, `foods-final.json`, doğrulanmış `turkomp-foods.csv` (635 gıda).
- **HSGM 2020 Toplu Beslenme Rehberi:** `/tmp/opencode/research/tuber/toplu-beslenme.pdf` (540 sayfa) ve `toplu-beslenme.txt`.
- **TÜBER 2022:** `/tmp/opencode/research/tuber/tuber-tam.pdf` ve `tuber-tam.txt`.
- **Kaggle yemek.com tarif seti:** `/tmp/opencode/research/kaggle/recipe-ingredient-nutrition-dataset-turkish-english-.json` (685 tarif, 866 malzeme).
- **Crawl çıktıları:** `/tmp/opencode/research/*.md` (Lezzet, EVA.Insight, Bmag, Kalorita, Kaggle/HF sayfaları).

Repoda yalnızca **64 jenerik malzeme** ve **122 kanonik kayıt** var; tam TürKomp veya 685 tariflik set içe aktarılmıyor.

## Neden 645 TürKomp kaydını doğrudan import etmiyoruz?

TürKomp'un tamamı değerli bir referans ama kullanıcı arayüzü için fazla detaylı. "Kuzu eti, bel / but / kol / sırt", "Pirinç, Osmancık", "Ekmek, beyaz, tuzsuz" gibi yüzlerce satır, arama ekranında aynı yemeğin onlarca varyantı gibi görünür. Bu projede:

- Tam TürKomp yalnızca **kaynak** olarak kullanıldı; repoda tutulmuyor.
- Tariflerde gereken **64 jenerik malzeme** seçildi.
- Kullanıcıya gösterilecek kayıtlar **tek kanonik isim**le tutuldu.
- Kesim/çeşit/bölge varyantları bilinçli olarak dışarıda bırakıldı.

Bu, "daha çok veri" yerine "daha az ama doğru kayıt" yaklaşımıdır.
- Sonraki adım: listeyi 150 kayda kadar genişlet, sonra kullanıcı geri bildirimiyle düzelt.