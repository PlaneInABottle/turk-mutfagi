# Fotoğraf kutusu

Buraya fotoğraf bırakabilirsin; ama otomatik işlenmez. Fotoğrafı bana sohbette gönderdiğinde ben okuyup projeye eklerim. Bu klasör, dosyaları düzenli tutmak için.

## İsimlendirme

- Ürün etiketi: `2026-12-06_urun_marka-adi.jpg`
- Yemek: `2026-12-06_yemek_tavuk-pilav.jpg`
- Tarif sayfası: `2026-12-06_tarif_mercimek-corbasi.jpg`
- Menü: `2026-12-06_menu_kafe-adi.jpg`

## Ürün fotoğrafı için ideal kareler

1. Ön yüz: marka + ürün adı + gramaj.
2. Arka yüz: 100 g başına besin tablosu.
3. Barkod: net ve okunur.
4. Varsa porsiyon bilgisi (1 adet = X g).

## Yemek fotoğrafı için

- Yemeğin adı (biliyorsan).
- Yaklaşık porsiyon: kaşık/kepçe sayısı veya gram.
- İçindekiler: bildiğin malzemeler.
- Kaç kişilik yaptığın.

## İşlem

Fotoğrafı sohbete at, "bunu ekle" de. Ben:

1. Fotoğraftan adı/malzemeleri/besin değerlerini çıkarırım.
2. Gerekirse sana eksik bilgileri sorarım (özellikle porsiyon gramı).
3. `data/curated/custom-foods.csv` veya `data/curated/recipes.csv` dosyasına eklerim.
4. `python3 scripts/build.py` + `python3 scripts/check_canonical.py` çalıştırırım.
5. Güncel `dist/oltt-meals.csv` / `dist/oltt-recipes.csv` dosyalarını veririm.

Not: Fotoğraftan tek başına gram tahmini yapılmaz. OLT'nin kendi AI'si de fotoğraftan gram üretmez; sadece yemek adı/adet çıkarır. Porsiyonu senin söylemen veya tarifin gramajlı olması gerekir.