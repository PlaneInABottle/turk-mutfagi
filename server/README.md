# ont-sync — yemek/tarif senkron sunucusu

OpenNutriTracker fork'unun telefon üzerinde tek dokunuşla senkron edebilmesi için
minimal FastAPI sunucusu. DB ve state yok: sunucu, `scripts/build.py` çıktısı
`dist/oltt-meals.csv` ve `dist/oltt-recipes.csv` dosyalarını **kopyalamadan,
her istekte taze okuyup** yayınlar.

Sunucu yalnızca `127.0.0.1`'e bind olur (LAN/tailnet IP'sine bind yok);
dış erişim, yapılacaksa, makinedeki `tailscale serve` üzerinden ayrıca kurulur.

## Kurulum

Gereksinim: Python 3.12.

Runtime venv'ine **yalnızca** `server/requirements.txt` kurulur. Bu dosya,
test edilmiş sürümlere kesin pinlenmiştir (`fastapi==0.166.0`, `uvicorn==0.56.0`,
starlette dahil transitive bağımlılıklarıyla); sürüm yükseltirken venv'de test
edip `pip freeze` çıktısıyla birlikte güncelleyin.

```bash
python3 -m venv server/.venv
server/.venv/bin/python -m pip install -r server/requirements.txt
```

## Çalıştırma

```bash
server/.venv/bin/python server/app.py
# ONT_SYNC_PORT=8082 varsayılanı kullanılır; dinlenen adres daima 127.0.0.1
```

## Ortam değişkenleri (env)

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `ONT_SYNC_PORT` | `8082` | Dinlenecek port (yalnızca `127.0.0.1`); 1-65535 dışı/parse edilemez değer net hata mesajıyla çıkış yapar |
| `ONT_SYNC_LIBRARY_DIR` | `<repo>/dist` | CSV'lerin okunduğu dizin |
| `ONT_SYNC_APK_DIR` | `<ONT_SYNC_LIBRARY_DIR>/apk` | Sunulacak `.apk` dosyalarının dizini |
| `ONT_SYNC_PHOTOS_DIR` | `<repo>/photos` | Fotoğraf kök dizini (`recipe_images/`, `meal_images/`, `index.json`) |
| `ONT_SYNC_FAVOURITES_FILE` | `<repo>/data/favourites.json` | Favoriler kaynak dosyası |
| `ONT_SYNC_TEMPLATES_FILE` | `<repo>/data/activity-templates.json` | Aktivite şablonları kaynak dosyası |
| `ONT_SYNC_BACKUP_DIR` | `<repo>/backups` | Günlük backup dosyalarının yazılacağı dizin |
| `ONT_SYNC_TOKEN_FILE` | `/etc/ont-sync/token` | Bearer token dosyası (yoksa üretilir) |

Kütüphane dosyaları: dizindeki gerçek adlar `oltt-meals.csv` / `oltt-recipes.csv`
olduğu için bunlar öncelikli aranır; yoksa `meals.csv` / `recipes.csv` adları da
kabul edilir. Dosyalar her istekte yeniden okunur (sha256 ve satır sayımları anlıktır).

## Endpointler

| Yol | Auth | Açıklama |
|---|---|---|
| `GET /healthz` | yok | `200 {"status":"ok"}` |
| `GET /v1/library/manifest` | Bearer | Şema `{"schema":1,"library_version","generated_at","counts","files","photos","favourites","activity_templates"}`; `library_version = sha256(meals_sha + ":" + recipes_sha + ":" + photos_digest + ":" + favourites_digest + ":" + templates_digest)[:12]` (`photos_digest = sha256("\n".join(sorted(kind:name:path:sha256)))` foto yoksa `sha256("")`; `favourites_digest`/`templates_digest` = geçerli girişlerin kanonik JSON sha256'sı (`json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",",":"))`), boş/yoksa `sha256("")`), `counts.meals` veri satırı sayısı, `counts.recipes` tekil `recipe_name` sayısı, `photos[]` her biri `{kind,name,path,sha256,bytes}` |
| `GET /v1/library/meals.csv` | Bearer | `text/csv; charset=utf-8`, `ETag: "<sha256>"`, `If-None-Match` → `304` |
| `GET /v1/library/recipes.csv` | Bearer | aynı |
| `GET /v1/library/photos/<path>` | Bearer | Görsel dosya (`recipe_images/<dosya>` veya `meal_images/<dosya>`); içerik tipi uzantıya göre, `ETag`/`304`, `Cache-Control: private, no-store`, `nosniff` |
| `POST /v1/backup` | Bearer | Günlük yedeğini kaydeder (aşağıya bakın); `GET` bu yolda tanımsız (`405`) |
| `GET /files/<name>.apk` | yok | Yalnızca APK dizinindeki düz basename'li `.apk` dosyaları; traversal yasak, yoksa `404` |

`401` yanıtları `WWW-Authenticate: Bearer` başlığı taşır; başarılı `/v1/*`
yanıtları `Cache-Control: private, no-store` ile döner; APK yanıtına
`X-Content-Type-Options: nosniff` eklenir.

Hata gövdeleri: eksik/yanlış token → `401 {"error":"unauthorized"}`;
CSV yoksa → `404 {"error":"library_missing"}`;
okunamaz/geçersiz utf-8 → `503 {"error":"library_unreadable"}`.

## Fotoğraflar

Fotoğraf dosyaları fotoğraf kökü (`ONT_SYNC_PHOTOS_DIR`, varsayılan `<repo>/photos`)
altında, türüne göre tek dosya adıyla ilgili alt dizine konur:

```text
photos/recipe_images/mercimek-corbasi.webp
photos/meal_images/balkabakli-kek.jpg
```

Hangi fotoğrafın hangi yemek/tarife ait olduğu `photos/index.json` ile eşleştirilir:

```json
{
  "photos": [
    {"kind": "recipe", "name": "Mercimek Çorbası", "path": "recipe_images/ornek.webp"},
    {"kind": "meal", "name": "Balkabaklı Kek", "path": "meal_images/ornek.jpg"}
  ]
}
```

Kurallar: `kind` yalnızca `recipe` | `meal`; `path` sırasıyla `recipe_images/` | `meal_images/`
ile başlamalı ve tek dosya adı segmenti içermeli (alt dizin/traversal yok);
uzantı `.webp`, `.jpg`, `.jpeg` veya `.png` olmalı; dosya fotoğraf kökü altında
mevcut olmalı. Uymayan girişler manifest'e girmez (atlama uyarısı loglanır);
`index.json` yoksa veya geçersizse manifest yine `200` döner ve `photos` boş olur.
Fotoğraf içeren manifest girdilerinin sha256'sı dosyadan hesaplanır; fotoğraf
eklenince/değişince veya index'teki kind/name/path düzeltmesinde
`library_version` da değişir.

İndirme `GET /v1/library/photos/<path>` ile Bearer token zorunludur (örn.
`/v1/library/photos/recipe_images/ornek.webp`).

## Favoriler ve aktivite şablonları

Manifest'e geriye uyumlu ek alanlar olarak `favourites` ve `activity_templates`
dahil edilir; yalnız bu alanlardaki değişim bile `library_version`'ı değiştirir.

- `data/favourites.json` (`{"favourites":[{"kind":"meal"|"recipe","name":"..."}]}`):
  geçerli girişler olduğu gibi yayınlanır. `kind` eksik/yanlış, `name` boş/yok veya
  giriş dict değilse atlanır (uyarı loglanır, giriş değeri loglanmaz).
- `data/activity-templates.json` (`{"templates":[{"name":"...","typical_kcal":450,"notes":"..."}]}`):
  `name` boş veya `typical_kcal` sayı değilse/negatifse giriş atlanır; `notes`
  yoksa boş string yayınlanır.
- Dosya yoksa veya geçersiz JSON ise ilgili alan boş liste olur; manifest yine `200` döner.

## Backup (günlük)

`POST /v1/backup` (Bearer zorunlu) günlük yedeğini kaydeder:

- Gövde bir JSON nesnesi olmalı ve `exported_at` (string) alanı bulunmalı;
  aksi halde `400 {"error":"bad_payload"}`.
- Boyut sınırı 10 MB: `Content-Length` üstündeyse gövde okunmadan, okuma
  sırasında aşılırsa o anda `413 {"error":"too_large"}` döner ve dosya yazılmaz.
- Başarıda gövde, backup dizininde `backup-YYYYMMDDHHMMSSZ.json` (UTC) olarak
  **birebir** saklanır (aynı dizinde tmp dosya + `os.replace` ile atomik yazılır;
  dizin gerekirse `0700` ile yaratılır). Yanıt: `200 {"stored":"<dosya>","bytes":<int>}`.
- Loga yalnızca endpoint + durum + bayt yazılır; gövde içeriği asla loglanmaz.
## Token

- Dosya yoksa `secrets.token_urlsafe(32)` (256-bit) ile üretilir; dizin `0700`, dosya `0600`.
- Auth: `Authorization: Bearer <token>`, sabit zamanlı (`secrets.compare_digest`) karşılaştırma.
  Token hiçbir loga/hata mesajına yazılmaz.
- **Bu makinedeki sapma:** `/etc/ont-sync/` yazılamadığı (user birimi / sudo yok)
  için token `~/.config/ont-sync/token` altında tutulur. Kod da
  varsayılan yol yazılamazsa bu fallback'e düşer; systemd birimi yolu açıkça ayarlar.
- Token'ı görmek (yalnızca kendi terminalinizde):

  ```bash
  cat ~/.config/ont-sync/token
  ```

- **Rotasyon:** token bellekte tutulduğundan rotasyon için servis yeniden başlatılmalı:

  ```bash
  systemctl --user stop ont-sync
  rm ~/.config/ont-sync/token        # yeniden başlatınca yenisi üretilir
  systemctl --user start ont-sync
  cat ~/.config/ont-sync/token       # yeni token'ı uygulamaya güvenilir kanaldan verin
  ```

  Eski token, servis yeniden başlayana kadar geçerlidir; sonra anında geçersiz olur.

## Güvenlik modeli

- **Loopback bind:** Sunucu yalnızca `127.0.0.1:$ONT_SYNC_PORT` dinler; LAN/tailnet
  IP'sine doğrudan bind yoktur.
- **Tailnet-only yayın:** Dış erişim yalnızca `tailscale serve` ile, tailnet içinde
  HTTPS 8449 üzerinden verilir (aşağıdaki komut). Tailnet'te başka cihazlar olsa
  bile `/v1/*` (manifest, CSV'ler, fotoğraflar) için Bearer token zorunludur;
  tailnet üyeliği tek başına yetkilendirme değildir.
- **Bearer token:** 256-bit (`token_urlsafe(32)`) token dosya `0600` ile tutulur
  (bu makinede `~/.config/ont-sync/token`; değer bu belgeye yazılmaz, yalnız yol).
  Karşılaştırma sabit zamanlıdır; token loglara/hata mesajlarına girmez,
  başarısız denemelerde yalnızca endpoint yolu ve durum kodu loglanır.
  Rotasyon: aşağıdaki Token bölümündeki adımlarla dosyayı yenileyip servisi
  yeniden başlatın ve yeni token'ı uygulamaya güvenilir kanaldan verin.
- **`/files/*.apk` neden auth'suz:** APK dosyasının içinde token veya kullanıcı
  verisi yoktur; korunan tek şey indirme URL'sinin kendisidir. Trade-off: tailnet
  erişimi olan ve dosya adını bilen biri APK'yı tokensız indirebilir. APK gizli
  bir içerik taşıyacak olursa bu endpoint auth arkasına alınmalı veya dosya
  tailnet ACL'iyle korunmalıdır.
- `/docs`, `/openapi.json` ve `/redoc` kapalıdır; API yüzeyi yalnızca yukarıdaki
  endpointlerden oluşur.
- **Backup:** Günlük yedeği hassas veri içerir; gövde içeriği loglanmaz (yalnızca
  endpoint + durum + bayt). Dosyalar `<repo>/backups/` altında `0700` dizinde
  tutulur; bu dizin `.gitignore`'da olduğundan repoya commit edilmez. Token
  rotasyonu backup dosyalarını etkilemez, yeni token ile POST'a devam edilir.
## systemd (user birimi)

`server/systemd/ont-sync.service` hazır birimdir (yollar bu repo'ya göre mutlaktır,
venv `/home/mirza/Documents/Projects/turk-mutfagi/server/.venv` kullanılır).
Makinede birim kurulu değilse:

```bash
cp server/systemd/ont-sync.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now ont-sync
systemctl --user status ont-sync
journalctl --user -u ont-sync -f
```

## Tailscale serve

Tailnet üzerinden HTTPS ile yayınlamak için:

```bash
tailscale serve --bg --https=8449 http://127.0.0.1:8082
tailscale serve status
```

Sunucu yine yalnızca `127.0.0.1:8082`'de dinler; 8449 portundaki HTTPS
terminasyonu tailnet katmanındadır.

## Testler

Testler ayrıca `requirements-dev.txt` ister (pytest/httpx ve dev'e özgü
transitive'leri; runtime pinlerini `requirements.txt` üzerinden alır):

```bash
server/.venv/bin/python -m pip install -r server/requirements-dev.txt
server/.venv/bin/python -m pytest server/tests -q
```

Testler `tmp_path` fixture'larıyla kendi küçük CSV ve fotoğraflarını yazar; gerçek
`dist/` ve `photos/` içeriğine bağımlı değildir.