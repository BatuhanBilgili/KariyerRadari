"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import SettingsForm from "@/components/SettingsForm";
import { fetchSentJobs, safeUrl, type SentJob } from "@/lib/jobs";
import { PLATFORM_NAMES, WORK_TYPE_NAMES, type Platform } from "@/lib/types";

type Tab = "jobs" | "settings";
const TABS: [Tab, string][] = [["jobs", "Gelen ilanlar"], ["settings", "Ayarlar"]];

const dayOf = (date: string) =>
  new Date(date).toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric", weekday: "long" });

export default function DashboardPage() {
  const [tab, setTab] = useState<Tab>("jobs");

  useEffect(() => {
    const sync = () => setTab(window.location.hash === "#ayarlar" ? "settings" : "jobs");
    sync();
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);

  const open = (next: Tab) => {
    setTab(next);
    history.replaceState(null, "", next === "settings" ? "#ayarlar" : window.location.pathname);
  };

  return (
    <div className="wrap">
      <div className="page-head"><h1>İlanlarım</h1></div>
      <div className="tabs" role="tablist" aria-label="İlanlarım">
        {TABS.map(([id, label]) => (
          <button key={id} type="button" role="tab" id={`tab-${id}`} aria-selected={tab === id} aria-controls={`panel-${id}`} onClick={() => open(id)}>
            {label}
          </button>
        ))}
      </div>
      {/* İkisi de açık kalır; sekme değişince kaydedilmemiş ayarlar kaybolmaz */}
      <div role="tabpanel" id="panel-jobs" aria-labelledby="tab-jobs" hidden={tab !== "jobs"}><JobList /></div>
      <div role="tabpanel" id="panel-settings" aria-labelledby="tab-settings" hidden={tab !== "settings"}><SettingsForm /></div>
    </div>
  );
}

function JobList() {
  // undefined: yükleniyor, null: giriş yapılmamış
  const [jobs, setJobs] = useState<SentJob[] | null | undefined>();
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [platform, setPlatform] = useState<Platform | "">("");

  useEffect(() => {
    fetchSentJobs().then(setJobs, (err: Error) => setError(err.message));
  }, []);

  if (error) return <p className="notice error" role="alert" style={{ marginTop: 24 }}>{error}</p>;
  if (jobs === undefined) return <p className="hint" role="status" style={{ marginTop: 24 }}>İlanlar yükleniyor…</p>;
  if (jobs === null) {
    return (
      <div className="placeholder" style={{ marginTop: 24 }}>
        <h2>İlanlarını görmek için giriş yap</h2>
        <p style={{ marginBlock: "10px 18px" }}>Sana gönderilen ilanlar kendi veritabanında duruyor. Bu tarayıcıda henüz giriş yapılmamış.</p>
        <Link href="/setup/" className="button">Kurulum sayfasına git</Link>
      </div>
    );
  }
  if (!jobs.length) {
    return (
      <div className="placeholder" style={{ marginTop: 24 }}>
        <h2>Henüz ilan gelmedi</h2>
        <p style={{ marginTop: 10 }}>İlk tarama bitince sana gönderilen ilanlar burada da listelenir. Önce Ayarlar sekmesinde ne aradığını yazdığından emin ol.</p>
      </div>
    );
  }

  const query = search.trim().toLocaleLowerCase("tr");
  const shown = jobs.filter(
    (job) =>
      (!platform || job.platform === platform) &&
      `${job.title} ${job.company ?? ""} ${job.location ?? ""}`.toLocaleLowerCase("tr").includes(query)
  );
  const days = new Map<string, SentJob[]>();
  for (const job of shown) {
    const day = dayOf(job.sent_at);
    days.set(day, [...(days.get(day) ?? []), job]);
  }

  return (
    <>
      <div className="filters">
        <input type="search" id="job-search" aria-label="İlanlarda ara" placeholder="Pozisyon, şirket veya şehir ara" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select id="job-platform" aria-label="Site" value={platform} onChange={(e) => setPlatform(e.target.value as Platform | "")}>
          <option value="">Bütün siteler</option>
          {Object.entries(PLATFORM_NAMES).map(([id, name]) => <option key={id} value={id}>{name}</option>)}
        </select>
      </div>
      {!shown.length && <p style={{ marginTop: 20 }}>Bu aramaya uyan ilan yok.</p>}
      {[...days].map(([day, dayJobs]) => (
        <section key={day}>
          <h2 className="day">{day}</h2>
          <ul className="jobs">
            {dayJobs.map((job) => (
              <li key={job.id}>
                <div>
                  <h3>{job.title}</h3>
                  <p className="muted">
                    {[...new Set([
                      job.company,
                      job.location,
                      job.work_type !== "unknown" && WORK_TYPE_NAMES[job.work_type],
                      PLATFORM_NAMES[job.platform],
                    ])].filter(Boolean).join(" · ")}
                  </p>
                  {job.ai_summary && <p>{job.ai_summary}</p>}
                </div>
                <p className="actions">
                  {safeUrl(job.url) && <a href={safeUrl(job.url)} target="_blank" rel="noopener noreferrer">İlanı aç</a>}
                  <Link href={`/cv-builder/?jobId=${job.id}`}>CV hazırla</Link>
                </p>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </>
  );
}
