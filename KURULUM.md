# Kurulum rehberi

Kod bilmen gerekmez. Adımları sırayla yap; her adımın sonunda **"Tamam mı?"** satırıyla kontrol et.

Takılırsan bu sayfanın adresini kullandığın yapay zekaya verip kaldığın adımı söyleyebilirsin.

## Başlamadan önce

**Gerekli hesaplar (hepsi ücretsiz):** [GitHub](https://github.com), [Supabase](https://supabase.com), Telegram.
**İsteğe bağlı:** yapay zeka özellikleri için [Google AI Studio](https://aistudio.google.com).

Kurulum sırasında birkaç değer alacaksın. Bir not defterine şu listeyi aç ve doldur:

| Değer | Nereden | Nereye girilecek |
|---|---|---|
| Project URL | Adım 2 | GitHub **ve** site |
| Publishable (anon) anahtar | Adım 2 | Yalnızca site |
| Secret (service_role) anahtar | Adım 2 | **Yalnızca GitHub** |
| Telegram bot token | Adım 3 | Yalnızca GitHub |
| Telegram Chat ID | Adım 3 | Yalnızca site |
| Gemini anahtarı (isteğe bağlı) | Adım 4 | Site; istersen GitHub |
| GitHub anahtarı (isteğe bağlı) | Adım 9 | Yalnızca Supabase Vault |

> **Önemli:** Secret anahtar, bot token ve şifreler parola gibidir. Kimseyle paylaşma; arkadaşına, yapay zekaya veya bir ekran görüntüsüne koyma. Kurulum bitince not defterindeki listeyi sil.

## Adım 1: Projeyi kendi GitHub hesabına kopyala

1. [Proje sayfasını](https://github.com/BatuhanBilgili/KariyerRadari) aç.
2. Sağ üstteki **Fork**'a, ardından **Create fork**'a bas.

**Tamam mı?** Sayfanın sol üstünde `senin-kullanıcı-adın/KariyerRadari` yazıyor.

## Adım 2: Veritabanını aç

Ayarların ve ilanların burada duracak.

1. [Supabase](https://supabase.com/dashboard)'de **New project**'e bas. Ad: `KariyerRadari`, bölge: Frankfurt (EU). Bir veritabanı şifresi oluştur ve sakla.
2. Proje hazır olunca sol menüden **SQL Editor**'ü aç.
3. [Bu dosyanın](supabase/migrations/001_initial_schema.sql) tamamını kopyala, editöre yapıştır ve **Run**'a bas.
4. **Authentication > Users > Add user > Create new user** ile kendine bir hesap aç. **Auto Confirm User** işaretli olsun. Siteye bu e-posta ve şifreyle gireceksin.
5. **Authentication > Sign In / Providers** sayfasında **Allow new users to sign up** seçeneğini kapat ve kaydet. Böylece başkası hesap açamaz.
6. Üstteki **Connect** düğmesinden **Project URL**'i, **Settings > API Keys** sayfasından **publishable** ve **secret** anahtarlarını not al. Anahtarları yanındaki kopyala düğmesiyle al; gizli haliyle (•••) kopyalanan anahtar çalışmaz.

**Tamam mı?** SQL Editor hata vermedi, **Users** listesinde hesabın görünüyor.

## Adım 3: Telegram botunu oluştur

1. Telegram'da **@BotFather**'ı aç, `/newbot` yaz. Bota bir ad ve `bot` ile biten bir kullanıcı adı ver.
2. BotFather'ın verdiği uzun **token**'ı not al.
3. Oluşturduğun botu aç ve **Başlat**'a (`/start`) bas. Bunu yapmazsan bot sana mesaj atamaz.
4. **@userinfobot**'a `/start` yaz, gönderdiği **Id** numarası senin Chat ID'n.

**Tamam mı?** Elinde bir token ve yalnızca rakamlardan oluşan bir Chat ID var.

## Adım 4: Yapay zeka anahtarı (isteğe bağlı)

İlanların CV'ne göre sıralanması, özetler ve CV taslağı için gerekir. İstemiyorsan atla.

1. [Google AI Studio](https://aistudio.google.com/api-keys)'da **Create API key**'e bas.
2. Anahtarı not al.

## Adım 5: Değerleri GitHub'a ekle

Kendi kopyanda **Settings > Secrets and variables > Actions** sayfasını aç. Her biri için **New repository secret**'a bas; adı aşağıdaki gibi, büyük harflerle yaz:

| Ad | Değer |
|---|---|
| `SUPABASE_URL` | Project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Secret (service_role) anahtar |
| `TELEGRAM_BOT_TOKEN` | Bot token |
| `GEMINI_API_KEY` | Gemini anahtarı (isteğe bağlı) |

<details>
<summary>Bildirimleri e-postayla da almak istersen</summary>

[Resend](https://resend.com)'de ücretsiz hesap açıp bir API anahtarı oluştur ve `RESEND_API_KEY` adıyla ekle. Kendi alan adını bağlamadıysan yalnızca Resend'e kayıt olduğun e-posta adresine gönderebilirsin. Alan adın varsa gönderen adresi `RESEND_FROM_EMAIL` adıyla ekle.
</details>

**Tamam mı?** Listede en az ilk üç ad görünüyor. GitHub değerleri bir daha göstermez, bu normal.

## Adım 6: Siteye bağlan

1. [Kurulum sayfasını](https://kariyerradari.netlify.app/setup/) **her zaman kullandığın tarayıcıda** aç.
2. **Project URL** ve **publishable** anahtarı gir, **Bağla**'ya bas.
3. Adım 2'de açtığın hesapla giriş yap.

**Tamam mı?** "Giriş yapıldı" yazısını ve e-postanı görüyorsun.

## Adım 7: Ne aradığını yaz

1. [Ayarlar](https://kariyerradari.netlify.app/dashboard/#ayarlar) sekmesini aç.
2. Bildirim yöntemi olarak **Telegram**'ı seç ve **Chat ID**'ni gir.
3. Pozisyonları ve konumları ekle. Her birini yazıp **Enter**'a bas.
   - **Konum:** Her yerden ilan istiyorsan `Türkiye` yaz. Yalnızca belirli iller istiyorsan `Türkiye` ekleme, illeri tek tek ekle (örneğin `Aydın` ve `İzmir`).
   - **Pozisyon:** 5-10 kelimeyle başla. Her kelime her il için ayrı aranır; çok fazla arama yaparsan siteler seni geçici olarak engelleyebilir.
4. İlanların CV'ne göre sıralanmasını istiyorsan CV'ni yükle ve Gemini anahtarını gir.
5. **Ayarları kaydet**'e bas.

![Ayarlar sekmesi, örnek verilerle](docs/ayarlar.png)

**Tamam mı?** "Kaydedildi. Bir sonraki taramada bu ayarlar kullanılır." yazısını görüyorsun.

> Başka bir cihazda Adım 6'yı tekrarlaman yeterli, ayarların kendiliğinden gelir.

## Adım 8: Çalıştır

1. GitHub'daki kopyanda **Actions** sekmesini aç ve **I understand my workflows, go ahead and enable them**'e bas.
2. Soldan **Scrape Jobs & Send Notifications**'ı seç. **Enable workflow** düğmesi görünüyorsa ona da bas.
3. **Run workflow > Run workflow** ile ilk taramayı başlat. Birkaç dakika sürer.

**Tamam mı?** Çalışma yeşil oldu ve Telegram'a mesaj geldi. Bundan sonra her gün, seçtiğin saatten sonra kendiliğinden çalışır.

## Adım 9: Bildirim zamanında gelsin (isteğe bağlı)

Bu adımla taramayı, seçtiğin saatte senin veritabanın başlatır. Atlarsan GitHub günde yalnızca iki kez, 09:47 ve 19:47'de (Türkiye saati) bakar ve saatlerce gecikebilir. Bildirimin o saatlerden sonra gelir. 09:00 dışında bir saat seçtiysen bu adımı atlama.

1. GitHub'da [yeni anahtar sayfasını](https://github.com/settings/personal-access-tokens/new) aç ve şunları seç:
   - **Token name:** `KariyerRadari`
   - **Expiration:** en fazla 1 yıl. Süresi dolunca yenisini oluşturman gerekir, takvimine not al.
   - **Repository access:** **Only select repositories**, ardından yalnızca `KariyerRadari`
   - **Permissions:** **Actions** ekle, **Read and write** yap. Başka izin verme.
2. **Generate token**'a bas ve anahtarı kopyala. GitHub onu bir daha göstermez.
3. Supabase'de **Integrations > Vault > Secrets** sayfasını aç. **Add new secret** ile şu iki kaydı ekle:

   | Ad | Değer |
   |---|---|
   | `github_repo` | `senin-kullanıcı-adın/KariyerRadari` |
   | `github_token` | Kopyaladığın anahtar |

4. [Bu dosyanın](supabase/migrations/003_start_on_time.sql) tamamını **SQL Editor**'de çalıştır.
5. Denemek için SQL Editor'de şunu çalıştır: `SELECT private.start_scan();`

**Tamam mı?** Bir dakika içinde GitHub'daki **Actions** sayfasında yeni bir çalışma görünüyor. Bugünkü bildirimin zaten geldiyse yeniden mesaj atmaz, bu normal.

Tarama bu saatte başlar, mesaj tarama bitince gelir. Bu, arama sayına göre 15-20 dakika sürebilir.

## Sorun giderme

| Belirti | Ne yapmalı |
|---|---|
| Telegram'a hiç mesaj gelmiyor | Botuna `/start` yazdığını, Chat ID'yi ve `TELEGRAM_BOT_TOKEN`'ı kontrol et. |
| Çalışma günlüğünde "Hiç kullanıcı bulunamadı" | Adım 7'de kaydetmemişsin ya da giriş yapmadan kaydetmişsin. |
| Çalışma kırmızı | Çalışmayı açıp **Run scraper** adımındaki son satırlara bak. Bir ilan sitesi o gün açılmamış olabilir; mesajın yine de gelmiş olabilir. |
| Bildirim saatlerce geç geliyor | Adım 9'u yap. Yaptıysan GitHub anahtarının süresi dolmuş olabilir: yenisini oluşturup Vault'taki `github_token` kaydını güncelle. |
| Mesajda "tam taranamadı" yazıyor | Site istekleri sınırlamış. Sık oluyorsa kelime veya il sayısını azalt. |
| Seçtiğim ilden az ilan geliyor | Küçük illerde her gün yeni ilan çıkmayabilir. Pozisyonun başka adlarını veya yakın illeri de ekle. |
| CV sayfasında ilan metni boş | Metin alınamamış. İlk 7 gün kendiliğinden yeniden denenir; beklemek istemezsen ilanı açıp metnini yapıştır. |
| Giriş yaparken `ISO-8859-1` hatası | Anahtar eksik kopyalanmış. Kopyala düğmesiyle yeniden al. |
| İlanlarda yapay zeka özeti yok | Metni alınamayan ilanlar özetlenmez. Mesajda "değerlendirme yapılamadı" yazıyorsa Gemini anahtarını kontrol et. |
| Bir süre sonra taramalar durdu | GitHub, 60 gün hareketsiz kalan projelerde zamanlanmış görevleri kapatabilir. **Actions** sayfasından yeniden aç. |

## Güncelleme

Projeyi daha önce kurduysan yenilikler kopyana kendiliğinden gelmez:

1. GitHub'daki kopyanda **Sync fork > Update branch**'e bas.
2. Veritabanını 31 Aralık 2026'dan önce kurduysan bir kez [002 numaralı dosyayı](supabase/migrations/002_secure_users_and_schedule.sql) SQL Editor'de çalıştır. Eski kaydını hesabına bağlama adımı dosyanın sonunda.
3. Yapmadıysan [Adım 9](#adım-9-bildirim-zamanında-gelsin-isteğe-bağlı)'u da yap. GitHub artık saatte bir değil, günde yalnızca iki kez bakıyor; bu adımı atlarsan bildirimin eskisinden geç gelebilir.
