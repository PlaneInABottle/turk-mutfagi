# Ne yapmalıyım? — daha iyi bir sistem için 10 adım

## 1. Önce OLT'de gürültüyü azalt

Ayarlar → Food databases:

- **Open Food Facts** zaten zorunlu, açık kalacak.
- **FDC Branded** → kapat (ABD markalı paketli ürünler; Türkiye'de işine yaramaz).
- **BLS** → kapalı kalsın (Almanca veritabanı).
- **FDC SR Legacy** → istersen kapat; "rice, cooked" gibi birkaç temel kayıt gider ama bizim custom food'larımız o açığı kapatıyor.
- **FDC Foundation + Survey** → açık kalsın.

Bu, arama listesini kısaltır; ama tek başına "pirinç" sorununu çözmez. Asıl çözüm 2. adım.

## 2. Kendi custom food setini yükle

Ayarlar → Import Custom Food Data → `dist/oltt-meals.csv`.

Bu 60 kayıt, tek başına yenilen temel besinler, zincir menü ürünleri ve kullanıcı isteğiyle eklenen kek/kaburga/burger/menü kayıtlarıdır. "Pirinç" aramasında artık "Pirinç (haşlanmış)", "burger" aramasında Big Mac / Whopper gibi kayıtlar üst sıralarda çıkar.

## 3. Tarif setini yükle

Aynı ekrandan `dist/oltt-recipes.csv`.

Bu 64 tarif, bileşik yemeklerdir. "Pirinç Pilavı", "Kavurmalı Pilav", "Mercimek Çorbası" gibi.

**Tek dosya:** `dist/oltt-recipes.csv` içinde 64 tarifin tamamı var. Tarif CSV'sini bir kez yükle; aynı dosyayı tekrar yüklersen tarifler kopyalanır.

## 4. Arama testini yap

Sırayla ara:

- `pirinç` → en fazla 2 anlamlı sonuç: "Pirinç (haşlanmış)" + "Pirinç Pilavı".
- `yumurta` → "Yumurta (haşlanmış)" + "Sucuklu Yumurta" (Menemen adında yumurta geçmediği için ayrı).
- `kavurma` → "Kavurma" (tarif malzemesi olarak) + "Kavurmalı Pilav".
- `çorba` → 5 gerçekten farklı çorba: Mercimek, Tarhana, Yayla, Ezogelin, Domates.
- `pilav` → 3 anlamlı sonuç: Pirinç Pilavı, Kavurmalı Pilav, Tavuk Pilav.
- `kebap` → 4 gerçekten farklı kebap: Adana, İskender, Beyti, Çökertme.
- `döner` → Tavuk Döner Dürüm.
- `burger` → Big Mac, McChicken, Cheeseburger, Whopper, Big King gibi marka ürünleri.
- `kek` → Balkabaklı Kek.
- `kaburga` → Koyun Kaburga (pişmiş).
- `sweet chili` → Fried Meister Sweet Chili Burger.
- `mix menü` → Fried Meister Mix Menü (Sweet Chili burger).
- `lavaş` → Lavaş.
- `döner` → Et Döner, Tavuk Döner Dürüm.
- `ıslak` → Islak Hamburger.
- `et dürüm` → Et Dürüm.
- `kandil` → Kandil Simidi.
- `yaban` → De Kuru Yaban Mersini.
- `sandviç ekmeği` → Unilüx Tam Buğday Sandviç Ekmeği.
- `tatlı biber` → Harras Sweet Chili Sos.
- `goralı` → Goralı.
- `sosisli` → Sosisli Sandviç, Goralı.
- `limonata` → Limonata.

4+ sonuç ve hepsi aynı yemeğin varyantıysa ya OFF paketli ürünleri geliyordur ya da gereksiz varyant eklemişsindir. Önce isimleri kontrol et; 3 pilav veya 4 kebap gibi gerçekten farklı yemekler sorun değil.

## 5. Yeni yemek eklerken "tek kayıt" kuralını uygula

- Aynı yemeğin sade/tereyağlı/şehriyeli versiyonlarını ayrı ayrı ekleme.
- Tek tarif yap; malzeme listesini kendi mutfağına göre düzenle.
- Gerçekten farklı yemekler ayrı kalabilir (Pirinç Pilavı / Kavurmalı Pilav / Tavuk Pilav). Aynı yemeğin gereksiz çeşitlemesini ekleme.
- Kesim/çeşit bazlı kayıt ekleme: kuzu bel, sırt, kol, but, bonfile, kontrfile, pirzola yok.

## 6. Bileşik yemekleri tarif olarak kur

Pilav, çorba, menemen, kuru fasulye, tavuk sote gibi yemekler tarif olmalı. Tarifte:

- Malzemeler gram cinsinden.
- `cooked_weight_g` = pişmiş toplam ağırlık (su dahil).
- `servings` = kaç porsiyon çıktığı.

Bu üçü doğruysa 100 g ve porsiyon kalorisi doğru çıkar. Su eklenen yemeklerde `cooked_weight_g` vermezsen kalori şişer.

## 7. Tek malzemeli şeyleri custom food yap

Haşlanmış pirinç, haşlanmış yumurta, yoğurt, peynir, ekmek, meyve gibi şeyler için tarif açma; custom food daha basit ve hızlı.

## 8. AI'yı bileşenlerle kullan

AI kalori üretmiyor; yiyecek + miktar çıkarıyor. En iyi sonuç:

```
2 yumurta, 30 g kavurma, 20 g kaşar
```

Tek cümle "kavurmalı kaşarlı yumurta" yazarsan model tek kalem döndürebilir ve veritabanında karşılığı olmayabilir. Malzemeleri ayır.

## 9. Tam TürKomp'u import etme

TürKomp 645 kayıt, 100 besin ögesi; referans olarak harika ama kullanıcı arayüzü için fazla detaylı. Bu projede sadece 69 jenerik malzeme var. Tam veriyi `/tmp/opencode/turkomp/` altında tut; repoya/uygulamaya alma.

## 10. Bakım ritmi

- Yeni yemek ekledikçe `python3 scripts/build.py` + `python3 scripts/check_canonical.py` çalıştır.
- `dist/recipe-summary.csv`'de 100 g ve porsiyon değerlerini kontrol et.
- Ayda bir "arama ekranında 3+ sonuç veren yemek" var mı diye bak; varsa varyantları birleştir.
- Kendi tarifin değiştiyse `data/curated/recipes.csv`'de gramajı güncelle; eski tarifi OLT'den silip yeniden import et. Tarif CSV'si aynı isimle güncellemez; yeniden import kopya oluşturur.

## Paketli ürünler

- Önce **barkod tara**; OFF'ta varsa hiçbir şey ekleme.
- OFF'ta yoksa veya değerler yanlışsa **barkodlu custom food** ekle; taramada senin kaydın öne geçer.
- Ayrıntı: `docs/paketli-urunler.md`.

## Kısa özet

**Az kayıt + doğru tarif + tek kanonik isim.** 129 kayıt hazır; 150 üst sınırına kadar sadece gerçekten farklı yemekleri ekle. Arama ekranında 1-3 anlamlı sonuç hedefle.