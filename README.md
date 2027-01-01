# KariyerRadarı

**İş ilanlarını senin yerine her gün takip eden, yenileri sana haber veren ücretsiz bir asistan.**

Aradığın pozisyonları ve şehirleri bir kez yazarsın. KariyerRadarı günde bir kez ilan sitelerine bakar, daha önce görmediğin ilanları bulur ve sana Telegram'dan ya da e-postayla gönderir. Beğendiğin ilana başvururken de CV ve ön yazı taslağı hazırlamana yardım eder.

![KariyerRadarı ana sayfası ve örnek günlük mesaj](docs/ana-sayfa.png)

## Ne işe yarar?

- **Aynı siteleri her gün tek tek gezmezsin.** LinkedIn, Indeed, İTÜ Arı Teknokent ve Boğaziçi Kariyer ilanları tek mesajda gelir.
- **Yalnızca ilgini çekenler gelir.** Pozisyonu, deneyimi ve uzaktan/hibrit/ofis tercihini sen belirlersin. İstersen bütün Türkiye'ye, istersen yalnızca seçtiğin illere bakılır.
- **Aynı ilan tekrar tekrar gelmez.** Sana gönderilen ilanlar hatırlanır.
- **Sana uygun olanlar üstte gelir.** Yapay zeka ilanları CV'nle karşılaştırır, neden uyduğunu ve CV'nde neyin görünmediğini yazar (isteğe bağlı).
- **Başvuruya hazırlanırsın.** İlana göre CV ve ön yazı taslağı oluşturur (isteğe bağlı).

## Nasıl çalışır?

1. **Sen** sitede ne aradığını yazarsın.
2. **KariyerRadarı** her gün ilanlara bakar ve yenilerini ayırır.
3. **Telegram'ına veya e-postana** yeni ilanların listesi gelir.
4. **İlgini çeken ilanda** bağlantıya basar, başvurur ya da taslak hazırlarsın.

![Gelen ilanların listesi, örnek verilerle](docs/ilanlar.png)

## Kullanmaya başla

Herkes kendi kopyasını kurar; böylece ayarların ve CV'n sana ait hesaplarda durur. Kod yazman gerekmez ve kullanılan servislerin ücretsiz planları yeterlidir.

👉 **[Adım adım kurulum rehberi](KURULUM.md)**

### Yapay zekandan yardım al

ChatGPT, Claude, Gemini gibi bir asistana şu mesajı yapıştırabilirsin:

> KariyerRadarı'nı kurmak istiyorum. Önce şu iki dosyayı oku:
> https://github.com/BatuhanBilgili/KariyerRadari/blob/main/AGENTS.md
> https://github.com/BatuhanBilgili/KariyerRadari/blob/main/KURULUM.md
> Bana her seferinde tek bir adım anlat, bitirdiğimi söyleyince sonrakine geç. Şifre ve anahtarlarımı senden isteme, bana nereye yapıştıracağımı söyle.

## Bilgilerin nerede durur?

- Ayarların ve CV'n, **senin açtığın** veritabanında ve kullandığın tarayıcıda saklanır. Siteyi yayınlayan kişi bunları göremez.
- Yapay zeka özelliğini kullanırsan ilanlar ve CV'n Google Gemini'ye gönderilir. Ücretsiz planda Google bu verileri ürünlerini geliştirmek için kullanabilir ve çalışanları okuyabilir. İstemiyorsan bu özelliği hiç açma; ilan bildirimleri onsuz da çalışır.
- Ortak bilgisayarda kullandıysan işin bitince Kurulum sayfasından çıkış yap ve tarayıcıdaki site verilerini sil.

## Bilmen gerekenler

- **Hiçbir ilanı kaçırmayacağın garanti değildir.** İlan siteleri bazen istekleri sınırlar. Eksik kalan bir site olursa mesajda belirtilir.
- **Bildirim tam saatinde gelmeyebilir.** Ücretsiz çalıştığı servis işleri geciktirebilir. Kurulum rehberindeki [Adım 9](KURULUM.md#adım-9-bildirim-zamanında-gelsin-isteğe-bağlı) bunu büyük ölçüde çözer.
- **Uygunluk sıralaması bir tahmindir.** "Sana pek uymuyor" altındaki ilanlara da göz at, aralarında sana uyan çıkabilir.
- **Her ilanın metni alınamayabilir.** O zaman ilanı açıp metnini CV sayfasına kendin yapıştırırsın.
- **Yapay zeka hata yapabilir.** CV taslağında sana ait olmayan bir beceri ya da deneyim yazabilir. Göndermeden önce baştan sona oku, doğru olmayanı çıkar.
- **Sitelerin kurallarına uymak senin sorumluluğunda.** LinkedIn gibi bazı siteler, kullanım koşullarında otomatik veri toplamaya izin vermez. Projeyi yalnızca kendi iş araman için, az sayıda aramayla kullan; ilanları toplu halde paylaşma veya satma. Bir siteyi istemiyorsan ayarlardan kapatabilirsin.
- KariyerRadarı bu sitelerle bağlantılı değildir ve senin adına başvuru yapmaz.

## Katkıda bulun

Bir sorun bulduysan veya fikrin varsa [buradan yazabilirsin](https://github.com/BatuhanBilgili/KariyerRadari/issues). Kodla ilgilenenler için teknik notlar [AGENTS.md](AGENTS.md) dosyasında.

[MIT lisansı](LICENSE) ile paylaşılmıştır.
