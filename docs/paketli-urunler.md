# Türkiye'deki paketli ürünler: ne yapmalı?

## Kısa cevap

Paketli ürünler için **önce barkodu tara**. Open Food Facts (OFF) ürünü biliyorsa en doğru yol budur. Ürün yoksa veya değerler yanlışsa **barkodlu bir custom food** ekle. Barkodlu custom food, taramada OFF'un önüne geçer.

## OFF kapsamı

Aralık 2026 itibarıyla OFF'ta Türkiye etiketli yaklaşık **12.168 ürün** var. Ama kapsam düzensiz:

- Global markalar (Nutella, Toblerone, Kinder, Coca-Cola vb.) genelde iyi.
- Yerel markalar ve yeni ürünlerde eksik/yanlış kayıt olabilir.
- Aynı ürünün farklı gramajları ayrı barkodlardır.

## Barcode tarama sırası (uygulama kodu)

OLT bir barkodu okuttuğunda şu sıraya bakar:

1. **Senin barkodlu custom food'un** → varsa onu kullanır. (Kendi kaydın önceliklidir.)
2. **Önbellekteki tam OFF kaydı** → tekrar taramalarda hızlı/çevrimdışı.
3. **Canlı OFF API** → ancak yerelde eşleşme yoksa.

Yani:

- Barkodlu custom food → taramada OFF'u ezer.
- Barkodsuz custom food → taramada görünmez; sadece metin aramasında çıkar.
- Tarifler barkod taşımaz; tarifler bu aramaya katılmaz.

## Çikolata örneği

### Durum A: Ürün OFF'ta var

1. Ana ekran → + → öğün → **barkod tara**.
2. Ürün gelir; 100 g değerleri OFF'tan gelir.
3. Günlüğe 1 kare/1 dilim olarak eklemek için porsiyon birimini seç.
4. Hiçbir şey eklemene gerek yok. OFF güncellenirse değerler de güncellenir.

### Durum B: Ürün OFF'ta yok

1. Etiketi fotoğrafla: ön yüz + 100 g tablosu + barkod.
2. Tarifler → + → **Yeni Özel Yiyecek**:
   - Ad: "Marka Çikolata (sütlü)" gibi.
   - Barkod: etiketteki numara.
   - Basit mod: 1 porsiyon (ör. 1 kare = 10 g) için kcal/makro; veya
   - Gelişmiş mod: 100 g değerleri.
   - `serving_size` = 10 g.
3. Kaydet. Artık bu barkodu tarayınca senin kaydın gelir.
4. İstersen ürünü OFF'a da ekle; herkes faydalanır.

### Durum C: Ürün OFF'ta var ama değerler yanlış

- Barkodlu custom food oluşturup doğru değerleri gir. Taramada senin kaydın kullanılır.
- Veya OFF'ta ürünü düzelt; bu daha çok kişiye yarar ama daha yavaş.

## Etiketten 100 g değerine çevirme

Etikette sadece porsiyon değeri varsa:

```
100 g kcal = (porsiyon kcal / porsiyon gram) * 100
100 g protein = (porsiyon protein / porsiyon gram) * 100
... aynı formül karbonhidrat, yağ, şeker, lif için
```

Örnek: 1 kare = 10 g, 55 kcal → 100 g = 550 kcal. 1 kare protein 0,7 g → 100 g = 7 g.

Etiket "1 porsiyon = 25 g, 130 kcal" diyorsa → 100 g = 520 kcal.

## Aynı üründen kaç kayıt?

- **Barkodlu ürünlerde her barkod ayrı bir üründür.** Sütlü çikolata 80 g ile bitter 100 g farklı barkodlardır; ikisi de ayrı kayıt olabilir. Bu, "aynı yemeğin 50 varyantı" değildir; farklı ürünlerdir.
- Ama aynı barkodu iki kez ekleme. Barkod varsa uygulama çakışmayı yakalar; yoksa isimle eşleşir.
- Aynı ürünün farklı gramajları ayrı barkodludur; tarama ile ayırt edilir, elle varyant üretme.

## Pratik öneri

- Sık yediğin 10-15 paketli ürünü bir kez tara; OFF'ta olanları hiç ekleme.
- OFF'ta olmayanları barkodlu custom food olarak ekle.
- Çikolata, cips, bisküvi gibi ürünlerde porsiyon küçük olduğu için `serving_size` doğru olsun; yoksa 100 g'lık kayıt kazara fazla kalori yazar.
- Etiket fotoğrafını `inbox/` klasörüne atıp bana gönderebilirsin; değerleri çıkarıp CSV'ye eklerim. Ayrıntı: `docs/fotograf-akisi.md`.

## Bu projeyle ilişkisi

- `dist/oltt-meals.csv` içindeki 60 custom food; jenerik temel besinler + McDonald's, Burger King gibi zincir menü ürünleri. Paketli market ürünleri için yine barkod/OFF kullan.
- Paketli ürünleri bu CSV'ye topluca ekleme; barkodla tek tek yönet. **Luppo Sandviç Kek (tekli)** kullanıcı isteğiyle tek kayıt olarak eklendi; normalde barkod/OFF tercih edilir.
- **Barkodlu ürünler server sync ile de gelir:** ürünü bana gönderdiğinde (barkod + besin tablosu fotoğrafı yeterli) `data/curated/custom-foods.csv`'ye `brands` + `barcode` alanlarıyla satır eklenir, `build.py` dist CSV'sine yazar, "Şimdi güncelle" sonrası barkod taramasında uygulama önce **senin barkodlu custom kaydına** bakar (OFF'tan önce). Aynı ürünün farklı gramajı farklı barkoddur; isimler benzersiz kalsın diye grama göre ayırt edilir (örn. `Marka Ürün (82 g)`).
- Kendi Türk ürünlerini OFF'a eklemek, uzun vadede en iyi çözüm: bir kez girersin, herkes ve tüm uygulamalar kullanır.