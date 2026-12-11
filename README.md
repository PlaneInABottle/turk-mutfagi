# Türk Mutfağı + Fast Food — OpenNutriTracker için sade yemek ve tarif seti

Bu proje, OpenNutriTracker'da **günlük hayatta gerçekten yediğimiz sade Türk yemeklerini ve popüler fast food ürünlerini** aramada öne çıkarmak için kuruldu. Amaç yüzlerce varyant eklemek değil: "pirinç" yazınca paketli Osmancık pirinci yerine **"Pirinç (haşlanmış)"** ve **"Pirinç Pilavı"** görmek.

## Temel kural: tek kayıt

- **Bir yemek = bir kayıt.** Aynı yemeğin "sade", "tereyağlı", "şehriyeli", "nohutlu", "bel", "sırt", "kol" gibi onlarca varyantı eklenmez.
- Aynı yemeğin gereksiz varyantı eklenmez. Gerçekten farklı yemekler ayrı kalabilir (ör. Pirinç Pilavı / Kavurmalı Pilav / Tavuk Pilav; beyaz ekmek / tam buğday ekmek).
- Kesim/çeşit bazlı **ayrı kayıtlar** (kuzu bel, kuzu sırt, kuzu kol…) **hiç eklenmez**. Tariflerde tek jenerik malzeme kullanılır; tavuk but gibi yaygın tek kesimler tarif malzemesi olarak kalabilir.
- Bileşik yemekler **tarif** olur; malzeme değişince kalori otomatik güncellenir. Tek başına yenilen şeyler ve **zincir menü ürünleri** (Big Mac, Whopper, Zinger gibi) **custom food** olur.

Bu sayede "pirinç" aramasında 1-2 sonuç, "yumurta" aramasında en fazla birkaç anlamlı sonuç görürsün; 50 tane benzer kayıt çıkmaz.

## Neden gerekli?

OpenNutriTracker'da Open Food Facts (OFF) her zaman açıktır ve paketli ürünleri döndürür. "Pirinç" aramasında Osmancık paketlerinin çıkmasının nedeni budur. Uygulama kendi eklediğin **custom food** ve **tarifleri** her zaman uzak veritabanlarının üstünde gösterir. Yani doğru çözüm veritabanlarını kapatmak değil, sade isimlerle kendi kayıtlarını eklemek.

## Hızlı başlangıç

1. CSV'leri üret ve kanonik kuralları denetle:
   ```bash
   python3 scripts/build.py
   python3 scripts/check_canonical.py
   ```
2. OpenNutriTracker → Ayarlar → **Import Custom Food Data**:
   - `dist/oltt-meals.csv` → 60 custom food (temel besinler + fast food)
   - `dist/oltt-recipes.csv` → 62 tarif (bileşik yemekler)
   - Tarif CSV'sini bir kez yükle; aynı dosyayı tekrar yüklersen tarifler kopyalanır.
3. AI metin veya fotoğraf yolunu kullan: "2 yumurta, 30 g kavurma, 20 g kaşar" gibi bileşenleri ayrı yaz; ya da doğrudan "Pirinç Pilavı 1 porsiyon".

## Proje yapısı

```
data/reference/ingredients.csv    63 sade malzeme (TürKomp, 100 g değerleri; ayrı kesim varyantı yok)
data/curated/custom-foods.csv     60 custom food (temel besinler + fast food)
data/curated/recipes.csv          62 tarif (satır = malzeme)
scripts/build.py                  OLT CSV'lerini ve kontrol özetini üretir
dist/oltt-meals.csv               OLT'ye yüklenecek custom food CSV'si
dist/oltt-recipes.csv             OLT'ye yüklenecek tarif CSV'si (62 tarif)
dist/recipe-summary.csv           100 g ve porsiyon başına kontrol tablosu
docs/opennutritracker.md          OLT'de custom food vs tarif, CSV formatları, veritabanı ayarları
docs/arastirma.md                 Kaynak araştırması: ne var, ne işe yarar, lisansı ne?
docs/populer-yemekler.md          Sade popüler Türk yemekleri listesi ve öncelik sırası
docs/populerlik-arastirmasi.md     Hangi yemeklerin hangi popülerlik kaynağına göre seçildiği
docs/fast-food.md                 Fast food / zincir ürünleri ve veri kaynakları
docs/audit-2026-12-06.md          Genel veri ve OLT import audit raporu
docs/ne-yapmali.md                OLT'de ne yapmalı: 10 adımlık uygulama planı
docs/uygulama-secenekleri.md      "Örnek yemekler", "Özel Yemekler", tarifler ve diğer uygulama seçenekleri
docs/fotograf-akisi.md            Fotoğraf göndererek güncelleme akışı
docs/paketli-urunler.md           Türkiye'de paketli ürünler, barkod ve çikolata örneği
inbox/README.md                   Fotoğraf bırakma ve isimlendirme rehberi
```

## Veri kaynakları

- **TürKomp** (TÜBİTAK MAM / Tarım ve Orman Bakanlığı): malzemelerin 100 g değerleri. Kişisel kullanım ücretsiz; ticari kullanım/yeniden dağıtım için sözleşme gerekir. Tam 645 kayıt bu repoda yok; yalnızca 64 jenerik malzeme türetildi.
- **HSGM 2020 Toplu Beslenme Rehberi**: 433 standart Türk yemeği, porsiyon başına resmî malzeme gramajları (Ek 6). Tariflerin omurgası.
- **TÜBER 2022**: standart porsiyon ölçüleri (ör. 1 porsiyon pilav 90-110 g).
- **USDA FoodData Central**: TürKomp'ta olmayan pişmiş temel besinler (haşlanmış pirinç, yumurta, tavuk göğsü vb.); CC0.
- **McDonald's Türkiye / Burger King Türkiye**: zincir ürünlerinin resmi porsiyon besin değerleri.
- **KFC / Popeyes / Domino's / Kova Waffle**: resmi tablo bulunamayan ürünlerde yaklaşık menü verileri (ayrıntı: `docs/fast-food.md`).

Ayrıntılı kaynak değerlendirmesi ve lisans notları: [`docs/arastirma.md`](docs/arastirma.md). Popülerlik araştırması: [`docs/populerlik-arastirmasi.md`](docs/populerlik-arastirmasi.md).

## Durum

- 60 custom food, 62 tarif, 64 jenerik malzeme.
- Hedef en fazla 150 sade kayıt; mevcut set 122 kayıt.
- Yeni yemek eklerken önce "bu gerçekten farklı bir yemek mi?" diye sor; aynı yemeğin varyantıysa ekleme, mevcut kaydı düzenle.

## Not

Bu proje kişisel kullanım için bir başlangıç setidir. Değerler kaynaklıdır ama ev tarifine göre yağ/miktar farkı sonucu ±%20-30 oynayabilir. Kendi tencerenize göre `data/curated/recipes.csv` içindeki gramajları güncelleyip yeniden build edin.

Fast food değerleri için: McDonald's ve Burger King resmi Türkiye tablolarına dayanır; KFC, Popeyes, Domino's ve Kova Waffle değerleri yaklaşık/tahminidir. Ayrıntı: `docs/fast-food.md`.