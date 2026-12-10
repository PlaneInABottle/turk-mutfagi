# Referans malzemeler

`ingredients.csv`, tariflerde kullandığımız **63 sade malzemenin** 100 g başına değerlerini tutar. Kaynak: TürKomp (Ulusal Gıda Kompozisyon Veri Tabanı), kişisel kullanım.

Bilinçli olarak **kesim/çeşit bazlı ayrı kayıtlar yok**: "kuzu bel", "kuzu sırt", "kuzu kol" gibi satırlar bu dosyaya alınmadı. Tariflerde gereken malzemeler tek jenerik kayıt olarak tutulur: "Dana eti", "Kuzu kıyma", "Tavuk but", "Tavuk göğsü" gibi. Amaç aynı etin onlarca kesimini ayrı ayrı listelemek değil; tarifte gereken tek makul kaydı kullanmak.

Tam TürKomp verisi (645 gıda) bu repoda tutulmaz; yalnızca `/tmp/opencode/turkomp/` altındaki çalışma kopyasından türetilmiştir. Ticari kullanım/yeniden dağıtım TürKomp lisansına bağlıdır.

## Sütunlar

- `ingredient_code` — TürKomp kodu (izlenebilirlik)
- `ingredient_name` — sade ad
- `kcal_per_100g`, `carbs_per_100g`, `fat_per_100g`, `protein_per_100g`
- `sugars_per_100g`, `saturated_fat_per_100g`, `fiber_per_100g` — bilinmiyorsa boş
- `source` — kaynak etiketi

## Yeni malzeme eklerken

1. Tek bir jenerik ad seç; kesim/çeşit ekleme.
2. TürKomp'tan 100 g değerlerini al; yoksa USDA FDC kullan.
3. `ingredients.csv`'ye ekle, `scripts/build.py` ile yeniden üret.