# OpenNutriTracker: AI, custom food ve tarif farkı

Bu not, OpenNutriTracker (OLT) kaynak kodundaki `CsvMealImporter`, `CsvRecipeImporter`, `RecipeEntity`, `MealEntity` ve ayarlar ekranına dayanır. Amaç: "örnek yemek" ile "tarif" arasındaki farkı ve AI'nın bu işte ne yaptığını netleştirmek.

## 1. AI kalori hesaplamıyor

OLT'de modelin çıktısı yalnızca şu alanlardan oluşur:

- `query` — yiyecek adı (senin dilinde)
- `quantity` — opsiyonel miktar
- `unit` — sabit birim listesi (g, ml, adet, kg, lb…)
- `portion` — opsiyonel porsiyon ipucu

Şemada kalori/protein/karbonhidrat alanı yoktur. Model `calories` gibi bir alan döndürse bile Dart tarafı onu atar. Sayılar cihazdaki Open Food Facts / USDA / BLS / TürKomp kayıtlarından gelir; AI sadece "ne yediğini" ve "ne kadar" olduğunu çıkarır. Fotoğraf yolunda miktar tahmini bilinçli olarak atılır; sadece adet/porsiyon istenir, gram/ml modelden gelmez.

Bu yüzden "kavurmalı kaşarlı yumurta" gibi bileşik bir şeyi tek cümle yazınca model tek kalem döndürebilir ve veritabanında karşılığı olmayabilir. Malzemeleri ayırmak en iyi sonucu verir:

```
2 yumurta, 30 g kavurma, 20 g kaşar
```

## 2. "Örnek yemek" (custom food) nedir?

Ayarlar → Import Custom Food Data ekranındaki **"Örnek yemekler (csv/json)"** dosyası, tek bir besin kaydının şablonudur.

- Bir satır = bir yiyecek.
- Zorunlu: `name`, `kcal_per_100g`.
- Opsiyonel: `brands`, `barcode`, `carbs_per_100g`, `fat_per_100g`, `protein_per_100g`, `sugars_per_100g`, `saturated_fat_per_100g`, `fiber_per_100g`, `serving_size`.
- İçe aktarılınca `MealEntity` olur; kaynağı `custom` olur.
- 100 g değerleri sabittir; tarif gibi malzemelerden yeniden hesaplanmaz.
- `serving_size` verirsen günlüğe eklerken 1 porsiyon = o gram olur (ör. 1 dilim ekmek 25 g).
- Barcode boşsa yeniden import aynı isimle eşleşip günceller; barcode varsa barcode ile eşleşir.

**Ne zaman kullan:** Tek başına yenilen, tarifi olmayan şeyler: haşlanmış pirinç, haşlanmış yumurta, beyaz peynir, yoğurt, simit, elma…

## 3. "Tarif" nedir?

**"Örnek tarifler (csv/json)"** ise birden fazla malzemeden oluşan yemektir.

- CSV'de bir satır = bir malzeme; aynı `recipe_name` satırları tek tarifte gruplanır.
- Zorunlu: `recipe_name`, `ingredient_name`, `ingredient_amount`, `ingredient_unit`, `ingredient_kcal_100`.
- Opsiyonel: `recipe_description`, `recipe_servings`, `recipe_total_weight_g`, `recipe_tags`, malzeme makroları.
- İçe aktarılınca `RecipeEntity` olur; kaynağı `recipe` olur.
- OLT malzemelerden toplam kalori/makro ve 100 g başına değer hesaplar (`ComputeRecipeNutritionUseCase`).
- `recipe_total_weight_g` verirsen pişmiş ağırlığı ezer; vermezsen malzeme gramajlarının toplamını kullanır. Çorba/pilav gibi su eklenen yemeklerde **pişmiş ağırlığı mutlaka ver**; yoksa 100 g değeri yanlış çıkar.
- `recipe_servings` verirsen günlüğe "porsiyon" birimiyle eklenebilir; 1 porsiyon = `total_weight / servings`.
- Tarif düzenlenirse eski günlük kayıtları değişmez (günlük girdileri snapshot'tır). "Son kullanılanlar" listesi ise tarif hâlâ varsa güncel hâlini gösterir. Silinen tarif son snapshot'ıyla kalır.
- Tarifler CSV yedeğinde değil, yalnızca JSON yedeğinde/QR paylaşımında taşınır.
- **Önemli:** CSV tarif importu her seferinde yeni bir UUID üretir; aynı `recipe_name` mevcut tarifle eşleştirilmez. Yani aynı CSV'yi iki kez yüklersen tarifler kopyalanır. Güncelleme için önce eski tarifi sil veya yalnızca yeni tarifleri içeren bir CSV yükle.

**Ne zaman kullan:** Birden fazla malzemeli, porsiyonlanan yemekler: pilav, çorba, menemen, kuru fasulye, tavuk sote, kısır, kek…

## 4. İkisinin pratik farkı

| | Custom food ("örnek yemek") | Tarif |
|---|---|---|
| Girdi | 1 satır = 1 yiyecek | 1 satır = 1 malzeme, `recipe_name` ile gruplama |
| Hesaplama | Değerler sabit, sen girersin | OLT malzemelerden hesaplar |
| Porsiyon | `serving_size` ile | `recipe_servings` + `recipe_total_weight_g` ile |
| Güncelleme | Satırın 100 g değerlerini düzeltirsin | Malzeme/miktarı düzeltirsin, yeniden hesaplanır |
| Günlük kaydı | Snapshot | Snapshot (eski günler değişmez) |
| Arama | Kendi kaydın üst sırada | Kendi kaydın üst sırada |
| AI eşleşmesi | İsimle | İsimle (tarif `MealEntity`'ye çevrilir) |
| Ne için | Tek besin | Bileşik yemek |

Kısaca: **tek başına yenilen şey → custom food; tarifle yapılan yemek → tarif.** Bir tarifi custom food'a sıkıştırmak mümkün ama malzeme değişince elle yeniden hesaplaman gerekir; tarif bunu otomatik yapar.

## 5. CSV formatları (tam başlıklar)

### Custom food / örnek yemekler

```csv
name,brands,barcode,kcal_per_100g,carbs_per_100g,fat_per_100g,protein_per_100g,sugars_per_100g,saturated_fat_per_100g,fiber_per_100g,serving_size
```

- Sadece `name` ve `kcal_per_100g` zorunlu.
- Ondalık ayırıcı olarak nokta kullan; virgüllü ondalık gerekiyorsa hücreyi çift tırnak içine al (`"1,5"`).

### Tarifler

```csv
recipe_name,recipe_description,recipe_servings,recipe_total_weight_g,recipe_tags,ingredient_name,ingredient_brands,ingredient_amount,ingredient_unit,ingredient_kcal_100,ingredient_carbs_100,ingredient_fat_100,ingredient_protein_100,ingredient_sugars_100,ingredient_sat_fat_100,ingredient_fiber_100
```

- Aynı tarifin ilk satırında tarif seviyesi alanlar dolu olur; sonraki satırlarda boş bırakılabilir (ilk dolu değer kazanır).
- `ingredient_unit` için `g`, `ml`, `kg`, `l`, `cl`, `dl`, `mg`, `oz`, `fl oz`, `serving` desteklenir. `serving` yalnızca malzemenin `servingQuantity`'si varsa çalışır; karışıklık olmasın diye gram kullan.
- `recipe_tags` virgülle ayrılır (ör. `pilav,tereyağlı`); hücreyi tırnak içine al.

## 6. Gıda veritabanları ve "SR Legacy"

Ayarlar → Food databases ekranında:

- **Open Food Facts (OFF)** her zaman açıktır, kapatılamaz. Barkod/ürün aramasını o sağlar. "Osmancık pirinç" gibi paketli sonuçlar buradan gelir.
- Seçilebilirler:
  - **FDC Foundation** — USDA'nın küçük, laboratuvar ölçümlü temel besin seti.
  - **FDC SR Legacy** — USDA'nın eski "Standard Reference" veritabanı (SR28). Yaklaşık 7.800 kayıt; jenerik besinler, çoğu ABD adlandırması; aynı besinin birçok varyantı olabilir (ör. 20 ayrı "Muffins" satırı). Son büyük güncelleme 2018 civarı.
  - **FDC Survey (FNDDS)** — ABD besin tüketim anketi yemekleri; hazır/karışık yemekler ve porsiyonlar içerir.
  - **FDC Branded** — ABD'de satılan markalı paketli ürünler; en büyük ve en gürültülü set.
  - **BLS** — Alman besin kompozisyon veritabanı; detaylı ama Almanca adlar.
- Varsayılan: Türkiye lokasyonunda BLS kapalı, diğerleri açık gelir (kod: `defaultFoodSourceToggles`).

### Kapatmalı mıyım?

- **FDC Branded** → Türkiye'de kullanmıyorsan kapat; en çok alakasız ABD ürününü o getirir.
- **BLS** → Türk yemekleri için gereksiz; zaten varsayılan olarak kapalı.
- **FDC SR Legacy** → Gürültü istemiyorsan kapatabilirsin; ama içinde "rice, cooked", "egg, boiled" gibi temel pişmiş değerler de var. Bizim custom food setimiz bu açığı kapattığı için kapatmak mantıklı.
- **FDC Foundation + Survey** → Açık kalsın; temel besinler ve porsiyonlar için faydalı.
- **OFF** → Kapatılamaz; Türk paketli ürünlerini barkodla okutacaksan zaten gerekli.

Önemli: Veritabanı kapatmak "pirinç" aramasında pişmiş pirinç çıkmasını **sağlamaz**. Off her zaman açık olduğu için Osmancık yine görünebilir. Asıl çözüm, bu projedeki gibi **custom food/tarif eklemek**; uygulama kendi kayıtlarını her zaman üstte gösterir.

## 7. Arama ve isimlendirme stratejisi

- İsimleri sade tut: "Pirinç (haşlanmış)", "Tereyağlı Pirinç Pilavı", "Mercimek Çorbası".
- Aynı yemeğin 10 varyantını ekleme; bir tane standart kayıt yeter.
- Bileşik yemeklerde tarif adı, AI'nın metinden çıkaracağı ada yakın olsun: "Kavurmalı Pilav", "Kuru Fasulye (etsiz)".
- Bir yemeğin birden çok adı varsa (ör. "pirinç pilavı" / "tereyağlı pilav"), ana adı en yaygın olan yap; alias'ı tarif açıklamasına veya `brands` alanına yazmak arama puanını artırabilir ama görünümü kirletebilir. Önce sade adla dene.

## 8. Tek kayıt kuralı (bu projenin ana kuralı)

- **Bir yemek = bir kayıt.** Aynı yemeğin "sade", "tereyağlı", "şehriyeli", "nohutlu" gibi varyantlarını ayrı ayrı ekleme; tek tarif yap, porsiyonu/garnitürü günlüğe eklerken sen seç.
- **Kesim/çeşit bazlı kayıt yok.** "Kuzu bel", "kuzu sırt", "kuzu kol", "but" gibi satırlar eklenmez; gerekiyorsa tek "Kuzu eti" veya hiç yok. Bu projede kıyma ve tavuk göğsü yeterli tutuldu.
- **En fazla 2 anlamlı varyant.** Ör. beyaz ekmek / tam buğday ekmek, beyaz peynir / kaşar. Bunlar gerçekten farklı besinler.
- Bir yemeğin 50 varyantı yerine **tek kanonik kayıt** + tarif içinde ayarlanabilir malzeme kullan. Arama ekranında 1-2 sonuç görmek, 50 sonuçtan iyidir.

## 9. Bu projedeki karar

- **Temel pişmiş besinler, zincir ürünleri ve kullanıcı kayıtları** → custom food (`dist/oltt-meals.csv`, 58 kayıt). Big Mac, Whopper, Zinger gibi ürünler tarif değil, marka bazlı custom food olarak tutulur; Balkabaklı Kek ve Koyun Kaburga gibi tekil kayıtlar da buradadır.
- **Bileşik yemekler** → tarif (`dist/oltt-recipes.csv`, 60 kayıt), pişmiş ağırlık ve porsiyon sayısı verilmiş.
- Böylece "pirinç" aramasında "Pirinç (haşlanmış)" ve "Pirinç Pilavı" olmak üzere 2 sonuç; "kavurma" aramasında kavurma ve kavurmalı pilav çıkar.