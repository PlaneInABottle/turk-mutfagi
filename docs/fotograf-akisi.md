# Fotoğraf göndererek güncelleme akışı

## Kısa cevap

Evet: buraya fotoğraf atabilirsin; ben okuyup projeye ekleyebilirim. Ama **kendiliğinden sürekli** güncellenen bir sistem değil. Her fotoğraf için bana "bunu ekle" demen gerekir. İstersen bunu yarı otomatik bir yerel script'e de çevirebiliriz; tam otomatik OLT senkronizasyonu ise uygulamanın desteklemediği bir şey.

## Ne tür fotoğraflar işe yarar?

### 1. Paketli ürün etiketi

İdeal kareler:

- Ön yüz: marka, ürün adı, gramaj.
- Arka yüz: **100 g başına** besin tablosu (kcal, protein, karbonhidrat, yağ; varsa şeker, doymuş yağ, lif).
- Barkod: net okunur.
- Porsiyon: "1 adet = 25 g" gibi.

Ben bunları okuyup `custom-foods.csv`'ye şu alanlarla eklerim:

```
name, category, kcal_per_100g, carbs_per_100g, fat_per_100g, protein_per_100g,
sugars_per_100g, saturated_fat_per_100g, fiber_per_100g, serving_size_g, source, notes
```

Barkodu da `notes` veya ayrı bir alan olarak tutarım; OLT CSV'sine `barcode` olarak koyarım.

### 2. Ev yemeği fotoğrafı

Fotoğraftan yemeğin adını ve malzemeleri çıkarabilirim; ama **gramını çıkaramam**. Şunları da yazarsan iyi olur:

- Yemek adı.
- Yaklaşık porsiyon (1 kepçe/1 tabak/200 g gibi).
- Kaç kişilik yaptığın.
- Bildiğin malzemeler ve miktarları.

Ben bunu `recipes.csv`'ye tarif olarak eklerim; pişmiş ağırlık ve porsiyon sayısını birlikte netleştiririz.

### 3. Tarif sayfası / menü fotoğrafı

- Tarif sayfasındaki malzeme listesini ve miktarları çıkarabilirim.
- Menüdeki yemek adlarını çıkarabilirim; ama menüde gramaj yoksa porsiyonu senin belirlemen gerekir.

## Sürekli güncelleme nasıl olur?

### Şu an: sohbet destekli

1. Fotoğrafı buraya at.
2. Ben veriyi çıkarırım, eksikleri sorarım.
3. `data/curated/*.csv` güncellenir.
4. `python3 scripts/build.py` + `python3 scripts/check_canonical.py` çalışır.
5. Yeni `dist/oltt-meals.csv` / `dist/oltt-recipes.csv` dosyalarını OLT'ye import edersin.

Bu yöntem "sürekli"dir ama **her fotoğraf için bir mesaj** gerektirir; arka planda kendi kendine çalışmaz.

### Yarı otomatik (istersen kurulabilir)

Bir `inbox/` klasörüne fotoğraf bırakıldığında:

1. Yerel bir script fotoğrafı bir görsel modele (OpenAI/Anthropic/OpenRouter vb.) gönderir.
2. Modelden JSON olarak ürün adı, marka, barkod, 100 g değerleri ister.
3. Script `custom-foods.csv`'ye satır ekler.
4. Build/check çalışır.

Bunun için bir API anahtarı ve küçük bir Python script gerekir. OLT'nin kendi AI'si bu iş için kullanılmaz; o sadece yiyecek adı + miktar çıkarır, besin değeri üretmez. İstersen bu script'i yazabilirim.

### Tam otomatik OLT senkronizasyonu

OLT'de custom food/tarifler için canlı bir bulut senkronizasyonu yok. Yollar:

- CSV/JSON import (manuel).
- Tarif paylaşımı QR (cihazdan cihaza).
- Uygulamayı fork edip kendi senkronizasyonunu eklemek (büyük iş).

Yani "fotoğraf at → OLT'de anında görünsün" ancak uygulama değiştirilirse olur. Mevcut uygulamada fotoğraf → CSV → import adımı gerekir.

## Çikolata gibi paketli ürünler için pratik kural

- **Önce barkodu tara.** OFF'ta varsa ürünün kendi kaydı gelir; bu en doğru yol.
- **OFF'ta yoksa veya değerler yanlışsa** kendi custom food'unu ekle; barkodu da yaz. Barkodlu custom food, taramada OFF'un önüne geçer (uygulama önce kendi kayıtlarına bakar).
- **Barkodsuz eklersen** tarama yine OFF'u kullanır; senin kaydın sadece metin aramasında çıkar.
- Aynı ürünü iki kez ekleme; barkod varsa çakışmayı uygulama yakalar, yoksa isimle eşleşir.
- Çikolata gibi ürünlerde porsiyon genelde "1 kare = 10 g" olur; `serving_size_g` alanına onu yaz. Böylece günlüğe 1 kare olarak eklersin.
- Etikette sadece porsiyon değeri varsa 100 g'a çevir: `100 g kcal = porsiyon kcal / porsiyon gram * 100`.

## Sınırlar

- Fotoğraftan porsiyon gramı tahmin etmiyorum; OLT'nin AI'si de etmiyor.
- Ürün etiketindeki değerler hatalıysa veya eksikse, kaynağı (etiket mi, OFF mı) belirtmek önemli.
- Türkiye'de OFF kapsamı düzensiz: global markalar iyi, yerel markalar değişken. Bu yüzden barkod + etiket fotoğrafı en sağlam yol.