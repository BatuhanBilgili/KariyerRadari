"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import CvField from "@/components/CvField";
import Document from "@/components/Document";
import { findUnknownNumbers, generateCv, type CvRequest, type CvResult } from "@/lib/gemini";
import { fetchJob, fetchSentJobs, safeUrl, type SentJob } from "@/lib/jobs";
import { downloadPdf } from "@/lib/pdf";
import { DEFAULT_PROFILE, loadProfile, saveProfile, type Profile } from "@/lib/profile";
import type { JobListing } from "@/lib/types";

type Tab = "match" | "cv" | "letter";
type Target = { title: string; company: string; description: string; url?: string; retrying?: boolean };

const EMPTY_TARGET: Target = { title: "", company: "", description: "" };
const TAB_NAMES: Record<Tab, string> = { match: "Uyum", cv: "CV", letter: "Ön yazı" };

// scraper/descriptions.py eksik metinleri bu kadar gün yeniden dener
const RETRY_DAYS = 7;

const toTarget = (job: JobListing): Target => ({
  title: job.title,
  company: job.company ?? "",
  description: job.description ?? "",
  url: safeUrl(job.url),
  retrying: Date.now() - Date.parse(job.scraped_at) < RETRY_DAYS * 86_400_000,
});

export default function CvBuilderPage() {
  const [profile, setProfile] = useState<Profile>(DEFAULT_PROFILE);
  const [ready, setReady] = useState(false);
  const [jobs, setJobs] = useState<SentJob[]>([]);
  const [target, setTarget] = useState<Target>(EMPTY_TARGET);
  const [jobId, setJobId] = useState("");
  const [editingCv, setEditingCv] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [wantCv, setWantCv] = useState(true);
  const [wantLetter, setWantLetter] = useState(true);
  const [language, setLanguage] = useState<CvRequest["language"]>("auto");

  const [result, setResult] = useState<CvResult | null>(null);
  const [tab, setTab] = useState<Tab>("match");
  const [editingResult, setEditingResult] = useState(false);
  const [confirmed, setConfirmed] = useState<string[]>([]);
  // Önceki turlarda onaylananlar; yeniden hazırlanırken unutulmasın
  const [accepted, setAccepted] = useState<string[]>([]);
  const [edited, setEdited] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const resultRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const load = async () => {
      const linkedId = new URLSearchParams(window.location.search).get("jobId");
      try {
        const { profile, signedIn } = await loadProfile();
        setProfile(profile);
        setEditingCv(!profile.old_cv_text);
        setShowSettings(!profile.gemini_api_key);
        const [sent, linked] = await Promise.all([
          fetchSentJobs(),
          linkedId && signedIn ? fetchJob(linkedId) : null,
        ]);
        setJobs(sent ?? []);
        if (linked) {
          setJobId(linked.id);
          setTarget(toTarget(linked));
        } else if (linkedId) {
          setError(
            signedIn
              ? "Bu ilan artık kayıtlı değil. İlan metnini aşağıya yapıştırabilirsin."
              : "İlan bilgilerinin dolması için Kurulum sayfasından giriş yap, sonra bağlantıya yeniden bas."
          );
        }
      } catch (err) {
        setError((err as Error).message);
      }
      setReady(true);
    };
    load();
  }, []);

  const setField = (field: keyof Profile, value: string) => setProfile((p) => ({ ...p, [field]: value }));

  const chooseJob = (id: string) => {
    const job = jobs.find((j) => j.id === id);
    setJobId(id);
    setTarget(job ? toTarget(job) : EMPTY_TARGET);
    setError("");
  };

  const saveMyDetails = async () => {
    setNote("");
    setError("");
    try {
      const where = await saveProfile(profile);
      setNote(where === "database" ? "Kaydedildi." : "Yalnızca bu tarayıcıya kaydedildi.");
      setEditingCv(!profile.old_cv_text);
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const generate = async (extra: string[]) => {
    const problem = !target.description.trim()
      ? "Önce ilan metnini ekle."
      : !profile.old_cv_text.trim()
        ? "Önce CV'ni ekle."
        : !wantCv && !wantLetter
          ? "CV veya ön yazıdan en az birini seç."
          : !profile.gemini_api_key.trim()
            ? "Gemini anahtarın eksik. \"Anahtar ve bağlantılar\" bölümünden ekle."
            : "";
    setError(problem);
    if (problem) {
      if (!profile.gemini_api_key.trim()) setShowSettings(true);
      return;
    }

    setStatus("Hazırlanıyor, genelde yarım dakikadan kısa sürer…");
    try {
      const output = await generateCv(
        profile.gemini_api_key,
        {
          jobTitle: target.title,
          company: target.company,
          jobDescription: target.description,
          cvText: profile.old_cv_text,
          links: [profile.github_url, profile.linkedin_url, profile.kaggle_url],
          wantCv,
          wantLetter,
          language,
          confirmed: extra,
        },
        (seconds) => setStatus(`Google şu an yoğun, ${seconds} saniye sonra yeniden denenecek…`)
      );
      setResult(output);
      setConfirmed([]);
      setAccepted(extra);
      setEdited(false);
      setEditingResult(false);
      // Onaylananlar eklendiyse kullanıcı belgenin son halini görmek ister
      setTab(extra.length ? (wantCv ? "cv" : "letter") : "match");
      requestAnimationFrame(() => resultRef.current?.scrollIntoView({ block: "start" }));
    } catch (err) {
      setError(
        err instanceof TypeError ? "Bağlantı kurulamadı. İnternetini kontrol edip tekrar dene." : (err as Error).message
      );
    }
    setStatus("");
  };

  const busy = Boolean(status);
  const tabs = (["match", "cv", "letter"] as Tab[]).filter((t) => t === "match" || result?.[t]);
  const text = result && tab !== "match" ? result[tab] : "";
  const unknownNumbers = text
    ? findUnknownNumbers(text, [
        profile.old_cv_text, target.description, target.title, target.company,
        profile.github_url, profile.linkedin_url, profile.kaggle_url,
      ])
    : [];

  const download = async () => {
    const name = [target.company, TAB_NAMES[tab]].filter(Boolean).join(" ").replace(/[\\/:*?"<>|]/g, "");
    try {
      await downloadPdf(text, `${name}.pdf`);
    } catch {
      setError("PDF hazırlanamadı. Sayfayı yenileyip tekrar dene.");
    }
  };

  return (
    <div className="wrap">
      <div className="page-head">
        <h1>İlana göre CV hazırla</h1>
        <p>CV&apos;ni ilanın istediklerine göre yeniden düzenler ve ön yazı taslağı yazar. Yapay zekaya CV&apos;nde olmayanı eklememesi söylenir, ama hata yapabilir; göndermeden önce oku.</p>
      </div>

      <div className="cv-grid">
        <div className="cv-form">
          <section aria-labelledby="step-job">
            <h2 id="step-job">İlan</h2>
            {jobs.length > 0 && (
              <div className="field">
                <label htmlFor="job-pick">Sana gönderilen ilanlardan seç</label>
                <select id="job-pick" value={jobId} onChange={(e) => chooseJob(e.target.value)}>
                  <option value="">Başka bir ilan yapıştıracağım</option>
                  {jobId && !jobs.some((j) => j.id === jobId) && <option value={jobId}>{target.title}</option>}
                  {jobs.map((job) => (
                    <option key={job.id} value={job.id}>
                      {job.title}{job.company ? `, ${job.company}` : ""}
                    </option>
                  ))}
                </select>
              </div>
            )}
            <div className="two">
              <div className="field">
                <label htmlFor="job-title">Pozisyon</label>
                <input id="job-title" type="text" value={target.title} onChange={(e) => setTarget({ ...target, title: e.target.value })} />
              </div>
              <div className="field">
                <label htmlFor="job-company">Şirket</label>
                <input id="job-company" type="text" value={target.company} onChange={(e) => setTarget({ ...target, company: e.target.value })} />
              </div>
            </div>
            <div className="field">
              <label htmlFor="job-text">İlan metni</label>
              {jobId && !target.description && (
                <div className="notice strong" style={{ marginBottom: 10 }}>
                  <p>
                    {target.retrying
                      ? "Bu ilanın metni henüz alınamadı, sistem arada yeniden deniyor. Beklemek istemezsen "
                      : "Bu ilanın metni alınamadı. Kullanmak için "}
                    {target.url ? (
                      <><a href={target.url} target="_blank" rel="noopener noreferrer">ilanı aç</a>, metnini kopyalayıp buraya yapıştır.</>
                    ) : "metnini bulup buraya yapıştır."}
                  </p>
                </div>
              )}
              <textarea id="job-text" value={target.description} onChange={(e) => setTarget({ ...target, description: e.target.value })} />
            </div>
          </section>

          <section aria-labelledby="step-cv">
            <h2 id="step-cv">CV&apos;n</h2>
            {!ready ? (
              <p className="hint" role="status">Bilgilerin yükleniyor…</p>
            ) : editingCv ? (
              <CvField value={profile.old_cv_text} onChange={(value) => setField("old_cv_text", value)} />
            ) : (
              <div className="saved-row">
                <span>Kayıtlı CV&apos;n kullanılacak</span>
                <button type="button" className="link" onClick={() => setEditingCv(true)}>Göster veya değiştir</button>
              </div>
            )}
          </section>

          <section aria-labelledby="step-output">
            <h2 id="step-output">Ne hazırlansın?</h2>
            <div className="choices" style={{ marginTop: 8 }}>
              <label><input type="checkbox" checked={wantCv} onChange={(e) => setWantCv(e.target.checked)} />CV</label>
              <label><input type="checkbox" checked={wantLetter} onChange={(e) => setWantLetter(e.target.checked)} />Ön yazı</label>
            </div>
            <div className="field" style={{ marginTop: 8 }}>
              <label htmlFor="language">Dil</label>
              <select id="language" value={language} onChange={(e) => setLanguage(e.target.value as CvRequest["language"])}>
                <option value="auto">İlan hangi dildeyse</option>
                <option value="tr">Türkçe</option>
                <option value="en">İngilizce</option>
              </select>
            </div>
          </section>

          <details open={showSettings} onToggle={(e) => setShowSettings(e.currentTarget.open)}>
            <summary>Anahtar ve bağlantılar</summary>
            <div className="field">
              <label htmlFor="gemini-key">Gemini anahtarı</label>
              <p className="hint">
                Ücretsiz anahtarı <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener noreferrer">Google AI Studio</a>&apos;dan alırsın.
              </p>
              <input id="gemini-key" type="password" autoComplete="off" value={profile.gemini_api_key} onChange={(e) => setField("gemini_api_key", e.target.value)} />
            </div>
            {([["linkedin_url", "LinkedIn"], ["github_url", "GitHub"], ["kaggle_url", "Kaggle"]] as const).map(([field, label]) => (
              <div className="field" key={field}>
                <label htmlFor={field}>{label} bağlantın</label>
                <input id={field} type="url" value={profile[field]} onChange={(e) => setField(field, e.target.value)} />
              </div>
            ))}
          </details>

          {ready && (editingCv || showSettings) && (
            <p className="actions" style={{ marginTop: 16 }}>
              <button type="button" className="button secondary" onClick={saveMyDetails}>Bilgilerimi kaydet</button>
              <span role="status">{note}</span>
            </p>
          )}

          <button type="button" className="button generate" disabled={!ready || busy} onClick={() => generate([])}>
            {busy ? "Hazırlanıyor…" : "Hazırla"}
          </button>
          {status && <p className="hint" role="status" style={{ marginTop: 10 }}>{status}</p>}
          {error && <p className="notice error" role="alert" style={{ marginTop: 12 }}>{error}</p>}
          <p className="small" style={{ marginTop: 12 }}>
            CV&apos;n ve ilan metni Google Gemini&apos;ye gönderilir. Ücretsiz planda Google bunları ürünlerini geliştirmek için kullanabilir.
          </p>
        </div>

        <div className="result" ref={resultRef}>
          {!result ? (
            <div className="placeholder">
              <h2>Sonuç burada çıkacak</h2>
              <ul>
                <li>İlanın istedikleriyle CV&apos;nin karşılaştırması</li>
                <li>CV&apos;nde görünmeyen şartlar</li>
                <li>Düzenleyip PDF olarak indirebileceğin CV ve ön yazı</li>
              </ul>
              {ready && !profile.old_cv_text && (
                <p style={{ marginTop: 16 }}>
                  CV&apos;ni daha önce kaydettiysen <Link href="/setup/">giriş yapınca</Link> kendiliğinden gelir.
                </p>
              )}
            </div>
          ) : (
            <>
              <div className="tabs" role="tablist" aria-label="Sonuç">
                {tabs.map((t) => (
                  <button
                    key={t} type="button" role="tab" id={`tab-${t}`} aria-selected={tab === t} aria-controls="panel"
                    onClick={() => { setTab(t); setEditingResult(false); }}
                  >
                    {TAB_NAMES[t]}
                  </button>
                ))}
              </div>

              <div role="tabpanel" id="panel" aria-labelledby={`tab-${tab}`}>
                {tab === "match" ? (
                  <>
                    <h3>Sende olanlar</h3>
                    {result.matches.length ? (
                      <table style={{ marginTop: 8 }}>
                        <thead><tr><th scope="col">İlan istiyor</th><th scope="col">CV&apos;nde</th></tr></thead>
                        <tbody>
                          {result.matches.map((m, i) => <tr key={i}><td>{m.requirement}</td><td>{m.evidence}</td></tr>)}
                        </tbody>
                      </table>
                    ) : (
                      <p>İlanla doğrudan eşleşen bir şey bulunamadı. Bu ilan sana uygun olmayabilir.</p>
                    )}

                    <h3>CV&apos;nde görünmeyenler</h3>
                    {result.missing.length ? (
                      <>
                        <p>Gerçekten sende olan varsa işaretle, belgeler onunla yeniden hazırlansın.</p>
                        <div style={{ marginTop: 6 }}>
                          {result.missing.map((item) => (
                            <div key={item}>
                              <label className="check">
                                <input
                                  type="checkbox" checked={confirmed.includes(item)}
                                  onChange={(e) => setConfirmed((c) => e.target.checked ? [...c, item] : c.filter((x) => x !== item))}
                                />
                                {item}
                              </label>
                            </div>
                          ))}
                        </div>
                        {confirmed.length > 0 && edited && (
                          <p className="notice strong" style={{ marginTop: 12 }}>Yeniden hazırlanınca elle yaptığın değişiklikler silinir.</p>
                        )}
                        {confirmed.length > 0 && (
                          <button type="button" className="button" style={{ marginTop: 12 }} disabled={busy} onClick={() => generate([...accepted, ...confirmed])}>
                            {busy ? "Hazırlanıyor…" : "Bunları ekleyip yeniden hazırla"}
                          </button>
                        )}
                      </>
                    ) : (
                      <p>Belirgin bir eksik bulunamadı.</p>
                    )}
                  </>
                ) : (
                  <>
                    <div className="toolbar">
                      <button type="button" className="button" onClick={download}>PDF indir</button>
                      <button type="button" className="button secondary" onClick={() => setEditingResult((v) => !v)}>
                        {editingResult ? "Düzenlemeyi bitir" : "Düzenle"}
                      </button>
                      <button
                        type="button" className="button secondary"
                        onClick={() => navigator.clipboard.writeText(text).then(() => setNote("Kopyalandı."), () => setNote("Kopyalanamadı."))}
                      >
                        Kopyala
                      </button>
                      <span role="status" className="muted" style={{ alignSelf: "center" }}>{!editingCv && !showSettings && note}</span>
                    </div>
                    {unknownNumbers.length > 0 && (
                      <p className="notice strong" style={{ marginBottom: 16 }}>
                        Şu sayılar CV&apos;nde ve ilanda geçmiyor, doğru olduklarını kontrol et: <strong>{unknownNumbers.join(", ")}</strong>
                      </p>
                    )}
                    {editingResult ? (
                      <textarea
                        className="editor" aria-label={`${TAB_NAMES[tab]} metni`} value={text}
                        onChange={(e) => {
                          setResult({ ...result, [tab]: e.target.value });
                          setEdited(true);
                        }}
                      />
                    ) : (
                      <Document markdown={text} />
                    )}
                  </>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
