# Yapay zeka asistanları için notlar

KariyerRadarı kişisel bir iş ilanı takipçisidir. Her kullanıcı kendi kopyasını kurar: kendi GitHub fork'u, kendi Supabase projesi, kendi Telegram botu. Ortak olan yalnızca statik sitedir (https://kariyerradari.netlify.app); kullanıcı verisi tutmaz.

## Kullanıcıya kurulumda yardım ediyorsan

Kaynağın [KURULUM.md](KURULUM.md). Oradaki sırayı izle.

1. Önce hangi adımda olduğunu sor. Her mesajda tek bir adım anlat, "Tamam mı?" kontrolü sağlanmadan sonrakine geçme.
2. Sade Türkçe kullan. Teknik terimi ilk geçtiği yerde bir cümleyle açıkla.
3. **Şifre, token veya anahtar isteme.** Kullanıcı yapıştırırsa kullanma ve tekrar etme; o anahtarı silip yenisini oluşturmasını öner.
4. `service_role` / `sb_secret_` anahtarı yalnızca GitHub Secrets'a girilir. Siteye yalnızca `publishable` / `anon` anahtarı girilir.
5. Hata olursa hata metnini iste, önce KURULUM.md'deki "Sorun giderme" tablosuna bak. Ekranda ne yazdığını bilmiyorsan tahmin etme, sor.
6. Tablo güvenliğini (RLS) kapatmayı veya `anon` rolüne yetki vermeyi çözüm olarak önerme. Bunlar CV'yi ve anahtarları herkese açar.
7. Arama sayısını düşük tut: kelime sayısı × konum sayısı, LinkedIn ve Indeed'in her birinde yapılan aramadır. `Türkiye` seçiliyse iller ayrıca aranmaz, tek konum sayılır. Yalnızca belirli illeri isteyen kullanıcı `Türkiye` eklememeli.

### Hızlı teşhis

| Kontrol | Beklenen |
|---|---|
| Supabase > Table Editor > `users` | Tek satır; `id`, Authentication > Users'daki hesabın kimliğiyle aynı |
| GitHub > Settings > Secrets | `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `TELEGRAM_BOT_TOKEN` |
| GitHub > Actions | Workflow etkin, son çalışmanın **Run scraper** adımı hatasız |
| Zamanında başlatma (Adım 9): `SELECT status_code, error_msg, created FROM net._http_response ORDER BY created DESC LIMIT 5;` | 200 veya 204. 401: anahtar geçersiz veya süresi dolmuş. 403: **Actions** izni eksik. 404: `github_repo` yanlış veya anahtar bu depoyu kapsamıyor. 422: GitHub'daki kopya güncel değil. Kayıtlar yaklaşık 6 saat tutulur |

## CV ve ön yazı hazırlamaya yardım ediyorsan

- Yalnızca kullanıcının CV'sinde yazan veya sana söylediği bilgileri kullan. Beceri, deneyim, tarih, sayı veya derece uydurma.
- İlanda istenip CV'de olmayan becerileri ayrı bir liste olarak göster ve kullanıcıya sor; onaylamadan ekleme.

## Kod üzerinde çalışıyorsan

| Yer | Görev |
|---|---|
| `scraper/main.py` | Akış: kullanıcı > tarama > filtre > tekrar kontrolü > CV ile karşılaştırma > bildirim |
| `scraper/scrapers/` | Her ilan sitesi için bir dosya |
| `scraper/scrapers/locations.py` | Hangi konumlar aranır, hangi ilan seçilen ile uyar. İl listesi `frontend/src/lib/locations.ts` içinde de var |
| `scraper/descriptions.py` | İlan metinlerini ilan sayfasından alır, alınamayanları tarama yapılmayan (yedek) çalışmalarda yeniden dener |
| `scraper/ai/report.py` | İlanları CV ile karşılaştırır. Alanı ve istenen deneyimi model çıkarır, uygunluğa `decide_fit` karar verir |
| `scraper/notifiers/` | Telegram ve e-posta |
| `scraper/ai/gemini.py` | Gemini istemcisi. Model adı `frontend/src/lib/gemini.ts` içinde de var, birlikte değiştir |
| `frontend/` | Next.js statik site (`output: export`), sunucu kodu yok |
| `supabase/migrations/` | `001` yeni kurulum, `002` eski kurulumları günceller, `003` (isteğe bağlı) taramayı bildirim saatinde Supabase'den başlatır |

```bash
# Tarayıcı (Python 3.11)
cd scraper && pip install -r requirements.txt
python -m unittest discover tests

# Site
cd frontend && npm install && npm run build
```

`python main.py` gerçek veritabanına yazar ve gerçek bildirim gönderir; deneme için testleri kullan.

Korunması gereken kurallar:

- Zamanlanmış başlatmalar `force=false` gönderir, yoksa bildirim saati gelmemiş kullanıcıya da mesaj gider. Bildirim saati kuralı hem `main.py` (`is_due`) hem `003` içindedir, birlikte değiştir.
- Bir ilan, ancak bildirimi ulaştıktan sonra "gönderildi" sayılır.
- Taranamayan site sessizce geçilmez, bildirimde belirtilir.
- LinkedIn'de il adı ülkeyle birlikte aranır (`Izmir, Türkiye`); yalnız il adı yurt dışından ilan getirir. Indeed il yerine plaka kodu yazar (`Nazilli, T09, Türkiye`).
- Gemini ilan başına çağrılmaz: bütün yeni ilanlar en fazla iki istekte değerlendirilir. İstek sayısını artırmadan önce ücretsiz kotayı düşün.
- Metni olmayan ilan için özet uydurulmaz, boş bırakılır.
- `users` satırını yalnızca sahibi okuyabilir. `NEXT_PUBLIC_*` değerleri siteye gömülür, oraya kişisel bağlantı bilgisi koyma.
- `python-jobspy` sürümü sabittir; `linkedin_scraper.py` onun iç yapısına bağlıdır. Yükseltirken testleri çalıştır.
- GitHub Actions tanımlanmamış secret'ı boş metin olarak verir; varsayılan değer için `os.environ.get("X") or "varsayılan"` kullan.
- İlan sitelerinin sınırlamalarını aşmaya yönelik proxy, sahte hesap veya CAPTCHA çözücü ekleme.
