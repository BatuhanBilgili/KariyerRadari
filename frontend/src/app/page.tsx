import Link from "next/link";
import { GITHUB_URL } from "@/components/Shell";

export default function HomePage() {
  return (
    <>
      <section className="hero">
        <div className="wrap hero-grid">
          <div>
            <h1>Yeni iş ilanları her gün sana gelsin</h1>
            <p className="lead">
              KariyerRadarı LinkedIn, Indeed, İTÜ Arı Teknokent ve Boğaziçi Kariyer&apos;e senin yerine
              bakar. Yeni çıkanları CV&apos;nle karşılaştırıp Telegram&apos;ına veya e-postana gönderir.
            </p>
            <p className="actions">
              <Link href="/setup/" className="button">Kuruluma başla</Link>
              <Link href="/dashboard/">Kurdum, ilanlarımı göster</Link>
            </p>
            <p className="small">Ücretsiz. Kurmak için kod yazman gerekmez.</p>
          </div>

          <figure className="report">
            <div className="report-body">
              <p className="report-title">4 yeni ilan, 1 tanesi sana uygun</p>
              <h2>Önce bunlara bak</h2>
              <article>
                <h3><mark>Junior Data Scientist</mark></h3>
                <p className="muted">Örnek Teknoloji · İstanbul · Indeed</p>
                <p>Python ve SQL bilen, müşteri verisiyle tahmin modelleri kuracak ekip üyesi aranıyor.</p>
                <p><strong>Neden:</strong> Bitirme projende aynı türde bir model kurdun.</p>
                <p><strong>CV&apos;nde yok:</strong> Bulut deneyimi</p>
              </article>
              <h2>Göz atabilirsin</h2>
              <article>
                <h3>İş Analisti</h3>
                <p className="muted">Örnek Banka · Ankara · LinkedIn</p>
                <p><strong>Neden:</strong> SQL biliyorsun, ama ilan bankacılık deneyimi de istiyor.</p>
              </article>
              <h2>Sana pek uymuyor</h2>
              <p className="muted">Senior Data Architect: 10 yıl deneyim isteniyor.</p>
              <p className="muted">Grafik Tasarımcı: Alanın farklı.</p>
            </div>
            <figcaption>Örnek günlük mesaj. İlanlar temsilidir.</figcaption>
          </figure>
        </div>
      </section>

      <section className="wrap section">
        <h2>Nasıl çalışıyor?</h2>
        <ol className="steps">
          <li>
            <h3>Ne aradığını yazarsın</h3>
            <p>Pozisyon, şehir, deneyim seviyesi ve uzaktan çalışma tercihin. Bir kez girmen yeterli.</p>
          </li>
          <li>
            <h3>Her gün senin için bakar</h3>
            <p>Daha önce gönderdiği ilanı tekrar göndermez. Bir siteye tam bakamadıysa bunu da yazar.</p>
          </li>
          <li>
            <h3>Beğendiğin ilana CV hazırlarsın</h3>
            <p>Mesajdaki bağlantı, ilan bilgileri doldurulmuş CV sayfasını açar.</p>
          </li>
        </ol>
      </section>

      <section className="band">
        <div className="wrap split">
          <div>
            <h2>CV&apos;ni ilana göre düzenler, eksikleri sana sorar</h2>
            <p>
              İlanın istediklerini CV&apos;nle yan yana koyar. Eksik görünen bir şey sende varsa işaretlersin,
              CV&apos;n onunla yeniden hazırlanır. Sonucu düzeltip yazısı seçilebilen bir PDF olarak indirirsin.
            </p>
            <p><Link href="/cv-builder/">CV sayfasını aç</Link></p>
          </div>
          <table>
            <caption>Örnek karşılaştırma</caption>
            <thead><tr><th scope="col">İlan istiyor</th><th scope="col">CV&apos;nde</th></tr></thead>
            <tbody>
              <tr><td>Python</td><td>2 projede kullanmışsın</td></tr>
              <tr><td>SQL</td><td>Staj deneyiminde var</td></tr>
              <tr><td>Docker</td><td><mark>Görünmüyor, sende var mı?</mark></td></tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="wrap section">
        <h2>Bilmen gerekenler</h2>
        <dl className="facts">
          <div>
            <dt>Bilgilerin kendi hesabında durur</dt>
            <dd>Herkes kendi kopyasını kurar. Ayarların ve CV&apos;n senin açtığın veritabanında saklanır.</dd>
          </div>
          <div>
            <dt>Yapay zeka isteğe bağlı</dt>
            <dd>
              Açarsan CV&apos;n ve ilan metni Google Gemini&apos;ye gider. Google ücretsiz planda bu verileri
              ürünlerini geliştirmek için kullanabilir.
            </dd>
          </div>
          <div>
            <dt>Her ilanı yakalayamaz</dt>
            <dd>İlan siteleri bazen istekleri sınırlar, bildirim de geç gelebilir. Önemli bir ilanı yalnızca buradan bekleme.</dd>
          </div>
          <div>
            <dt>Kodu herkese açık</dt>
            <dd>
              Nasıl çalıştığını <a href={GITHUB_URL} target="_blank" rel="noopener noreferrer">GitHub</a>&apos;da görebilirsin.
            </dd>
          </div>
        </dl>
      </section>
    </>
  );
}
