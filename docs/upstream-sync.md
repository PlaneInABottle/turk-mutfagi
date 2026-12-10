# Upstream güncellemelerini alma (fork senkron akışı)

Bu repo iki parçayı birlikte yaşatır:

1. **Veri + server** (bu repo, `turk-mutfagi`): kanonik yemek seti (`data/curated/`), CSV üretimi (`scripts/build.py`) ve ont-sync sunucusu (`server/`).
2. **Uygulama fork'u**: https://github.com/PlaneInABottle/OpenNutriTracker — `server-sync` branch'i upstream `main` (simonoppowa/OpenNutriTracker) üzerine tek feature commit'iyle oturur.

## Mimari özet

- Telefon, Tailscale üzerinden `https://mirza-ux433fn.taile7eb55.ts.net:8449` adresindeki ont-sync sunucusundan manifest + CSV + fotoğrafları çeker; token `~/.config/ont-sync/token` dosyasından okunup uygulamada bir kez girilir (secure storage'da saklanır).
- Uygulama iki paket olarak yan yana yaşar: Play sürümü (kalıcı, dokunulmaz) ve `ONT Develop` (`.develop` applicationId). Fork APK'sı imza farkı yüzünden Play sürümünün üstüne kurulamaz; geçiş Export/Import zip ile yapılır.
- Sunucu bu makinede `systemd --user` servisi (`ont-sync.service`), `127.0.0.1:8082` bind + `tailscale serve` 8449. home-servers compose stack'lerine dahil değildir (bilinçli karar; bkz. audit dokümanı).

## Upstream güncellemesi alma prosedürü

Fork klonu: `~/Documents/Projects/OpenNutriTracker-fork` (remote'lar: `origin` = PlaneInABottle fork'u, `upstream` = simonoppowa/OpenNutriTracker). Etkin branch: `server-sync`.

```bash
cd ~/Documents/Projects/OpenNutriTracker-fork
git checkout server-sync
git fetch upstream
git merge upstream/main        # veya: git rebase upstream/main (tarihçe temiz istenirse)
# çakışma çıkarsa aşağıdaki sıcak noktalara bak:
#   lib/core/utils/locator.dart            (DI kayıtları)
#   lib/features/settings/settings_screen.dart (SettingsTile satırı)
#   lib/l10n/intl_en.arb                   (serverSync* anahtarları)
#   pubspec.yaml / pubspec.lock            (crypto direct ilanı)
flutter pub get
dart run build_runner build --delete-conflicting-outputs
flutter analyze
flutter test
flutter build apk --flavor develop --release --build-number=<BIR_ONCEKININ_BIRI>
git add -A && git commit -m 'merge upstream <tag/tarih>' && git push origin server-sync
```

- Her release APK için `--build-number` bir artırılır (önceki: 71).
- Yeni APK'yı server'a koy: `cp build/app/outputs/flutter-apk/app-develop-release.apk /home/mirza/Documents/Projects/turk-mutfagi/dist/apk/OpenNutriTracker-<n>.apk` — telefon tarayıcısından `https://mirza-ux433fn.taile7eb55.ts.net:8449/files/OpenNutriTracker-<n>.apk` ile indirilir.
- Telefondaki mevcut ONT Develop'un üstüne kurulum, aynı keystore ile imzalandığı için veri kaybı olmadan güncellenir.

## Asla commitlenmeyecekler

- `~/keystores/ont-develop.jks` ve `android/key.properties` (imza anahtarı — **kaybedilirse uygulama güncellenemez**, yeni kurulum + export/import gerekir; şifreli yedeğini sakla)
- `.env` (CI stub değerleri)
- ont-sync token dosyası (`~/.config/ont-sync/token`, repo dışı)
- `backups/` (telefondan gelen günlük yedekleri)

## Veri güncelleme ritüeli (günlük akış)

1. Yeni kayıt/küçük düzeltme: `data/curated/custom-foods.csv` veya `data/curated/recipes.csv` düzenle (barkodlu ürün için `brands`/`barcode` kolonları; mikrobesinler için 17 mikro kolon).
2. `python3 scripts/build.py --strict && python3 scripts/check_canonical.py` temiz olmalı.
3. Fotoğraf: dosyayı `photos/recipe_images/` veya `photos/meal_images/` altına koy, `photos/index.json`'a giriş ekle.
4. Favori/şablon: `data/favourites.json` / `data/activity-templates.json` düzenle.
5. Telefon uygulamasında Ayarlar → Sunucu senkronu → **Şimdi güncelle**. Sunucu dosyaları istek anında okur, publish adımı gerekmez.

## Faz durumu

- Faz 1 (canlı): CSV + foto + mikrobesin + favori + şablon sync, backup push.
- Faz 2 (planlı, yok): açılışta otomatik manifest kontrolü, sunucudan silinen kaydı telefondan da silme politikası.
- Faz 3 (planlı, yok): tam REST CRUD, çok cihaz token'ı.
