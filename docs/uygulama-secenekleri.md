# OpenNutriTracker'daki "örnek yemek" ve "tarif" seçenekleri

Bu not, uygulamanın kendi kaynak kodundaki ekran ve metinlere dayanır. Amaç: Ayarlar → "Özel Gıda Verilerini İçe Aktar" ekranında görünen "Örnek yemekler" / "Örnek tarifler" ile "Tarifler" / "Özel Yemekler" sekmelerinin ne olduğunu netleştirmek.

## Kısa cevap

- **"Örnek yemekler (csv/json)"** = sadece **şablon dosya indirir**. Uygulamaya yemek eklemez. İndirilen dosyayı doldurup **"Yemekleri içe aktar"** ile içe aktarırsın.
- **"Örnek tarifler (csv/json)"** = sadece **tarif şablonu indirir**. Tarif eklemez. Doldurup **"Tarifleri içe aktar"** ile içe aktarırsın.
- **"Özel Yemekler"** = senin eklediğin/içe aktardığın tek yiyeceklerin listesi.
- **"Tarifler"** = senin oluşturduğun/içe aktardığın çok malzemeli tariflerin listesi.

Yani "örnek" = örnek dosya; "özel" = senin kaydın. Karıştırılması çok kolay.

## 1. Ayarlar → Özel Gıda Verilerini İçe Aktar

Ekranda üstte **CSV / JSON** seçici var. Seçime göre dört buton görünür:

### CSV seçiliyken

| Buton | Ne yapar? |
|---|---|
| **Örnek yemekler (csv)** | `opennutritracker-meals-sample.csv` dosyasını indirir. İçinde başlık + 2 örnek satır (muz, süt) vardır. Uygulamaya hiçbir şey eklemez. |
| **Yemekleri içe aktar (csv)** | Seçtiğin CSV'yi okur ve satırları **Özel Yemekler** kutusuna kaydeder. Günlüğe kayıt atmaz. |
| **Örnek tarifler (csv)** | `opennutritracker-recipes-sample.csv` dosyasını indirir. İçinde bir örnek tarif (Vanilla Cake) ve 3 malzeme satırı vardır. Uygulamaya bir şey eklemez. |
| **Tarifleri içe aktar (csv)** | Seçtiğin CSV'yi okur, `recipe_name` ile gruplar ve **Tarifler** listesine kaydeder. Günlüğe kayıt atmaz. |

### JSON seçiliyken

| Buton | Ne yapar? |
|---|---|
| **Örnek yemekler (json)** | `opennutritracker-meals-sample.json` dosyasını indirir. İçinde 3 örnek giriş vardır (muz, sütlü yulaf, Yunan salatası). Uygulamaya bir şey eklemez. |
| **Yemekleri içe aktar (json)** | **Bu, CSV'den farklı:** JSON'daki girişleri **günlüğe kayıt olarak ekler** (tarih + öğün tipi + miktar) ve ayrıca aynı isimle **Özel Yemekler** kutusuna kaydeder. Yani bu bir "günlük içe aktarma" yoludur, sadece şablon değildir. JSON'da `name`, `kcal`, `protein`, `carbs`, `fat` zorunlu; `mealType`, `amount`, `unit`, `date`, `serving_size` opsiyonel. |
| **Örnek tarifler (json)** | `opennutritracker-recipes-sample.json` dosyasını indirir. İçinde 2 örnek tarif vardır. Uygulamaya bir şey eklemez. |
| **Tarifleri içe aktar (json)** | JSON'daki tarifleri **Tarifler** listesine kaydeder. Günlüğe kayıt atmaz. |

### En önemli fark

- **CSV yemek importu** = sadece kayıtlı yemek kutusu (Özel Yemekler).
- **JSON yemek importu** = günlük kaydı + kayıtlı yemek kutusu.
- **CSV/JSON tarif importu** = sadece Tarifler listesi.
- **Tarif importu append-only:** her import yeni tarif kaydı (yeni UUID) oluşturur; aynı `recipe_name` güncelleme sayılmaz. Aynı CSV'yi tekrar yüklersen kopya oluşur.

Bu yüzden "sadece bir yemeği kaydetmek" istiyorsan CSV yemek importu daha güvenli. JSON yemek importu, örnek dosyayı denemek için kullanılırsa günlüğe de kayıt atar.

## 2. Tarifler sayfası

Ana ekranda **+ → Tarifler** veya **Profil → Tarifler** ile açılır. Üstte iki sekme vardır:

### Tarifler sekmesi

- Tarif listesi; arama ve etiket filtreleri.
- Bir tarife dokun → tarif detayı:
  - 100 g ve toplam besin özeti.
  - Malzeme listesi.
  - **"Bu Tarifi Kaydet"** → tarifi günlüğe ekler (porsiyon/gram seçerek).
  - **Paylaş** → tarifi QR kod olarak paylaşır.
  - **Düzenle** → tarif oluşturucuya gider.
  - **Çoğalt** → aynı tarifin kopyasını oluşturur.
  - **Sil** → tarifi siler; eski günlük kayıtları korunur.
- Uzun bas → çoklu seçim → toplu sil.

### Özel Yemekler sekmesi

- Senin eklediğin/içe aktardığın tek yiyeceklerin listesi.
- Bir kayda dokun → düzenle.
- Sil → o yemeği kullanan günlük girişleri de kaldırılır (uyarı gösterilir).
- **Diğer eylemler → "Başka bir özel yiyecekle birleştir"** → iki kopyayı birleştirir; kaybedilen kaydın günlük girişleri kazanan kayda taşınır. Bu, aynı yemeğin kopyalarını temizlemek için yerleşik araçtır.

### Sağ üstteki "+" menüsü

- **Tarif Oluştur** → yeni tarif.
- **Yeni Özel Yiyecek** → yeni custom food.
- **Tarifi içe aktar** → QR kod ile tarif içe aktarma (başka cihazdan paylaşılan tarif).

## 3. Tarif oluşturucu

- Tarif adı, açıklama, porsiyon sayısı, etiketler, fotoğraf.
- **Malzeme Ekle** → aynı yiyecek arama ekranı; malzeme seçip miktar/birim girersin.
- **Toplam ağırlık (g)** → pişmiş ağırlık; malzeme toplamından farklıysa elle girersin.
- Besin özeti (100 g ve toplam) canlı güncellenir.
- **Tarifi Kaydet** → Tarifler listesine ekler.
- Tarif detayında **"Bu Tarifi Kaydet"** ile tarifi günlüğe eklersin.

## 4. Yeni özel yiyecek formu

İki mod var:

- **Basit:** Bir porsiyon için toplam değerleri yazarsın (kcal + makrolar). Ev yemeği gibi "bir tabak = şu kadar" diyeceğin şeyler için hızlı.
- **Gelişmiş:** Porsiyon boyutu, serving size, base quantity ve 100 g/ml değerlerini ayrı ayrı girersin; mikrobesinler de açılır.

Ayrıca:

- Barkod (opsiyonel) → sonra tarayınca hatırlamak için.
- Fotoğraf (opsiyonel).
- **"Sonraki için kaydet"** → normal günlük eklerken yemeği Özel Yemekler kutusunda tutar. Tarifler sayfasından "Yeni Özel Yiyecek" ile açtığında zaten kayıt modundadır.

## 5. Yiyecek arama ekranı

Ana ekranda **+ → Kahvaltı/Öğle/Akşam/Ara Öğün** dediğinde gelen arama ekranı:

- **Ürünler** sekmesi → Open Food Facts / barkodlu paketli ürünler.
- **Yiyecek** sekmesi → besin veritabanları + senin Özel Yemekler'in + Tarifler'in.
- **Son Eklenenler** sekmesi → son kullandığın kayıtlar.

Tarifler "Yiyecek" sekmesinde görünür; listede tarif ikonuyla, detayda **"Özel Tarif"** etiketiyle ayrılır. Özel yemeklerin ayrı bir kaynak etiketi yoktur; doğrudan listede çıkar.

## 6. Hangi yolu ne zaman kullan?

| İhtiyaç | Yol |
|---|---|
| Tek bir yiyeceği kaydetmek (haşlanmış pirinç, peynir) | Tarifler → + → **Yeni Özel Yiyecek** veya CSV **Yemekleri içe aktar** |
| Çok malzemeli ev yemeği (pilav, çorba, menemen) | Tarifler → + → **Tarif Oluştur** veya CSV **Tarifleri içe aktar** |
| Geçmiş bir günün yemeklerini toplu girmek | **Yemekleri içe aktar (json)** (günlüğe ekler) |
| Tarifi başka cihaza taşımak | Tarif detayı → **Paylaş** (QR) → diğer cihazda + → **Tarifi içe aktar** |
| Aynı yemeğin kopyalarını temizlemek | Özel Yemekler → Diğer eylemler → **Birleştir** |
| Sadece şablon görmek | **Örnek yemekler / Örnek tarifler** (uygulamaya eklemez) |

## 7. Bu proje için anlamı

- `dist/oltt-meals.csv` → **Yemekleri içe aktar (csv)** ile Özel Yemekler'e gider.
- `dist/oltt-recipes.csv` → **Tarifleri içe aktar (csv)** ile Tarifler'e gider.
- JSON yemek importunu kullanma; günlüğe de kayıt atar. CSV bizim için doğru yol.
- "Örnek yemekler" / "Örnek tarifler" butonlarına basma; onlar sadece şablon indirir, bizim dosyalarımız zaten hazır.