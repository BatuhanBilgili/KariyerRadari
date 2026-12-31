"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import CvField from "./CvField";
import TagInput from "./TagInput";
import { coveredProvinces, PROVINCES, TURKEY } from "@/lib/locations";
import { DEFAULT_PROFILE, loadProfile, saveProfile, type Profile } from "@/lib/profile";
import {
  PLATFORM_NAMES, POPULAR_KEYWORDS, TIMEZONES, WORK_TYPE_NAMES,
  type NotificationMethod, type Platform, type WorkType,
} from "@/lib/types";

const EXPERIENCE_LEVELS = {
  internship: "Stajyer",
  entry: "Yeni başlayan",
  associate: "Uzman yardımcısı",
  mid_senior: "Deneyimli",
  director: "Direktör",
  executive: "Üst yönetim",
};
const METHODS: Record<NotificationMethod, string> = { telegram: "Telegram", email: "E-posta", both: "İkisi de" };
const LOCATIONS = [TURKEY, "İstanbul", "Ankara", "İzmir", "Germany", "United Kingdom"];

// LinkedIn'de her kelime her konum için ayrı aranır. İlk taramada 64 aramanın 27'si engellendi.
const MANY_SEARCHES = 30;

function Choices<T extends string>({ legend, hint, options, values, onChange }: {
  legend: string;
  hint?: string;
  options: Record<T, string>;
  values: T[];
  onChange: (values: T[]) => void;
}) {
  return (
    <fieldset className="field">
      <legend>{legend}</legend>
      {hint && <p className="hint">{hint}</p>}
      <div className="choices">
        {(Object.entries(options) as [T, string][]).map(([value, label]) => (
          <label key={value}>
            <input
              type="checkbox" checked={values.includes(value)}
              onChange={(e) => onChange(e.target.checked ? [...values, value] : values.filter((v) => v !== value))}
            />
            {label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

export default function SettingsForm() {
  const [profile, setProfile] = useState<Profile>(DEFAULT_PROFILE);
  const [state, setState] = useState<"loading" | "ready" | "saving" | "failed">("loading");
  const [signedIn, setSignedIn] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [testStatus, setTestStatus] = useState("");

  useEffect(() => {
    loadProfile().then(
      ({ profile, signedIn }) => {
        setProfile(profile);
        setSignedIn(signedIn);
        setState("ready");
      },
      (err: Error) => {
        setError(err.message);
        setState("failed");
      }
    );
  }, []);

  const set = <K extends keyof Profile>(field: K, value: Profile[K]) => {
    setProfile((p) => ({ ...p, [field]: value }));
    setMessage("");
  };

  const save = async () => {
    const wantsTelegram = profile.notification_method !== "email";
    const wantsEmail = profile.notification_method !== "telegram";
    const problem = !profile.platforms.length
      ? "En az bir ilan sitesi seç."
      : !profile.work_types.length
        ? "En az bir çalışma şekli seç."
        : wantsTelegram && !profile.telegram_chat_id.trim()
          ? "Telegram için Chat ID gerekli."
          : wantsEmail && !profile.email.trim()
            ? "E-posta bildirimi için adresini yaz."
            : "";
    setError(problem);
    if (problem) return;

    setState("saving");
    try {
      const where = await saveProfile(profile);
      setMessage(
        where === "database"
          ? "Kaydedildi. Bir sonraki taramada bu ayarlar kullanılır."
          : "Yalnızca bu tarayıcıya kaydedildi. Taramada kullanılması için giriş yap."
      );
      setSignedIn(where === "database");
    } catch (err) {
      setError((err as Error).message);
    }
    setState("ready");
  };

  const sendTest = async () => {
    const token = prompt("BotFather'ın verdiği token'ı yapıştır. Yalnızca bu deneme için kullanılır, kaydedilmez.");
    if (!token) return;
    setTestStatus("Gönderiliyor…");
    try {
      const response = await fetch(`https://api.telegram.org/bot${encodeURIComponent(token.trim()).replace("%3A", ":")}/sendMessage`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ chat_id: profile.telegram_chat_id, text: "KariyerRadarı bağlandı. İlanların bu sohbete gelecek." }),
      });
      const data = await response.json();
      setTestStatus(data.ok ? "Gönderildi, Telegram'ına bak." : `Gönderilemedi: ${data.description}`);
    } catch {
      setTestStatus("Gönderilemedi, bağlantını kontrol et.");
    }
  };

  if (state === "loading") return <p className="hint" role="status" style={{ marginTop: 24 }}>Ayarların yükleniyor…</p>;
  // Okunamayan ayarların üzerine boş değer kaydedilmesin
  if (state === "failed") return <p className="notice error" role="alert" style={{ marginTop: 24 }}>{error}</p>;

  const covered = coveredProvinces(profile.locations);
  const searches = profile.platforms.includes("linkedin")
    ? profile.search_keywords.length * Math.max(profile.locations.length - covered.length, 1)
    : 0;

  return (
    <form className="settings" onSubmit={(e) => { e.preventDefault(); save(); }}>
      {!signedIn && (
        <p className="notice strong" style={{ marginTop: 24 }}>
          Giriş yapmadın. Ayarların taramada kullanılması için önce <Link href="/setup/">giriş yap</Link>.
        </p>
      )}

      <section>
        <h2>Ne arıyorsun?</h2>
        <TagInput
          id="keywords" label="Pozisyonlar" hint="Yazıp Enter'a bas. Türkçe ve İngilizce adlarını ekleyebilirsin."
          values={profile.search_keywords} suggestions={POPULAR_KEYWORDS} onChange={(v) => set("search_keywords", v)}
        />
        <TagInput
          id="locations" label="Konumlar" hint="Türkiye seçersen her yerden, il seçersen yalnızca o ilden ilan gelir. Birden fazla il ekleyebilirsin."
          values={profile.locations} suggestions={LOCATIONS} options={[TURKEY, ...PROVINCES]} onChange={(v) => set("locations", v)}
        />
        {covered.length > 0 && (
          <p className="notice" role="status" style={{ marginTop: 14 }}>
            Türkiye seçili olduğu için her yerden ilan gelir. Yalnızca {new Intl.ListFormat("tr").format(covered)} istiyorsan
            Türkiye&apos;yi kaldır.
          </p>
        )}
        {searches > MANY_SEARCHES && (
          <p className="notice strong" style={{ marginTop: 14 }}>
            Bu seçimle LinkedIn&apos;de {searches} arama yapılır. LinkedIn bu kadarını engelleyip ilanları eksik gösterebilir.
            {" "}Birkaç kelime veya konum çıkarmanı öneririz.
          </p>
        )}
        <Choices legend="Çalışma şekli" options={WORK_TYPE_NAMES} values={profile.work_types} onChange={(v: WorkType[]) => set("work_types", v)} />
        {profile.work_types.includes("remote") && (
          <label className="check">
            <input type="checkbox" checked={profile.remote_global} onChange={(e) => set("remote_global", e.target.checked)} />
            Uzaktan ilanlarda konuma bakma, yurt dışını da getir
          </label>
        )}
      </section>

      <section>
        <h2>Nereye bakılsın?</h2>
        <Choices legend="İlan siteleri" options={PLATFORM_NAMES} values={profile.platforms} onChange={(v: Platform[]) => set("platforms", v)} />
        {profile.platforms.includes("linkedin") && (
          <Choices
            legend="Deneyim seviyesi" hint="Yalnızca LinkedIn'de geçerli. Hiçbirini seçmezsen hepsi gelir."
            options={EXPERIENCE_LEVELS} values={profile.experience_levels as (keyof typeof EXPERIENCE_LEVELS)[]}
            onChange={(v) => set("experience_levels", v)}
          />
        )}
        {(profile.platforms.includes("itu") || profile.platforms.includes("bogazici")) && (
          <label className="check">
            <input type="checkbox" checked={profile.fetch_all_univ} onChange={(e) => set("fetch_all_univ", e.target.checked)} />
            İTÜ ve Boğaziçi&apos;ndeki bütün yeni ilanları getir, pozisyona bakma
          </label>
        )}
      </section>

      <section>
        <h2>Sana nasıl ulaşsın?</h2>
        <fieldset className="field">
          <legend>Bildirim</legend>
          <div className="choices">
            {(Object.entries(METHODS) as [NotificationMethod, string][]).map(([value, label]) => (
              <label key={value}>
                <input type="radio" name="method" checked={profile.notification_method === value} onChange={() => set("notification_method", value)} />
                {label}
              </label>
            ))}
          </div>
        </fieldset>
        {profile.notification_method !== "email" && (
          <div className="field">
            <label htmlFor="chat-id">Telegram Chat ID</label>
            <p className="hint">Telegram&apos;da @userinfobot&apos;a /start yazınca gelen numara.</p>
            <div className="input-row">
              <input id="chat-id" type="text" inputMode="numeric" value={profile.telegram_chat_id} onChange={(e) => set("telegram_chat_id", e.target.value)} />
              <button type="button" className="button secondary" disabled={!profile.telegram_chat_id} onClick={sendTest}>Dene</button>
            </div>
            {testStatus && <p className="hint" role="status" style={{ marginTop: 6 }}>{testStatus}</p>}
          </div>
        )}
        {profile.notification_method !== "telegram" && (
          <div className="field">
            <label htmlFor="email">E-posta adresin</label>
            <input id="email" type="email" autoComplete="email" value={profile.email} onChange={(e) => set("email", e.target.value)} />
          </div>
        )}
        <div className="two">
          <div className="field">
            <label htmlFor="time">En erken saat</label>
            <input id="time" type="time" value={profile.notification_time} onChange={(e) => set("notification_time", e.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="timezone">Saat dilimi</label>
            <select id="timezone" value={profile.timezone} onChange={(e) => set("timezone", e.target.value)}>
              {TIMEZONES.map((tz) => <option key={tz}>{tz}</option>)}
            </select>
          </div>
        </div>
        <p className="hint" style={{ marginTop: 6 }}>Bildirim bu saatten sonraki ilk taramada gelir, gecikebilir.</p>
      </section>

      <section>
        <h2>CV&apos;n ve yapay zeka</h2>
        <p className="muted" style={{ marginTop: 6 }}>
          İsteğe bağlı. Doldurursan ilanlar CV&apos;ne uygunluğuna göre sıralanır. CV&apos;n ve ilanlar bunun için Google Gemini&apos;ye gönderilir.
        </p>
        <CvField value={profile.old_cv_text} onChange={(v) => set("old_cv_text", v)} />
        <div className="field">
          <label htmlFor="gemini-key">Gemini anahtarı</label>
          <p className="hint">
            Ücretsiz anahtarı <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener noreferrer">Google AI Studio</a>&apos;dan alırsın.
          </p>
          <input id="gemini-key" type="password" autoComplete="off" value={profile.gemini_api_key} onChange={(e) => set("gemini_api_key", e.target.value)} />
        </div>
        {([["linkedin_url", "LinkedIn"], ["github_url", "GitHub"], ["kaggle_url", "Kaggle"]] as const).map(([field, label]) => (
          <div className="field" key={field}>
            <label htmlFor={field}>{label} bağlantın</label>
            <input id={field} type="url" value={profile[field]} onChange={(e) => set(field, e.target.value)} />
          </div>
        ))}
      </section>

      <div className="save-bar">
        <button type="submit" className="button" disabled={state === "saving"}>
          {state === "saving" ? "Kaydediliyor…" : "Ayarları kaydet"}
        </button>
        {message && <span role="status">{message}</span>}
        {error && <span role="alert" style={{ color: "var(--error)" }}>{error}</span>}
      </div>
    </form>
  );
}
