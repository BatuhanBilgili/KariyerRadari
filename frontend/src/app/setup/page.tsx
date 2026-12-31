"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { GITHUB_URL } from "@/components/Shell";
import { getAnonKeyProblem, getSupabaseClient, initSupabaseClient } from "@/lib/supabase";

const GUIDE_URL = `${GITHUB_URL}/blob/main/KURULUM.md`;

/** Supabase'in İngilizce giriş hatalarını açıklar. */
function describeLoginError(message: string): string {
  if (/invalid login credentials/i.test(message)) return "E-posta veya şifre yanlış.";
  if (/email not confirmed/i.test(message)) return "Bu hesap onaylanmamış. Supabase'de hesabı açarken Auto Confirm User işaretli olmalı.";
  if (/fetch/i.test(message)) return "Veritabanına ulaşılamadı. Project URL ve anahtarı kontrol et.";
  if (/api key/i.test(message)) return "Anahtar bu projeye ait değil. Supabase'den yeniden kopyala.";
  return `Giriş yapılamadı: ${message}`;
}

export default function SetupPage() {
  const [ready, setReady] = useState(false);
  const [url, setUrl] = useState("");
  const [anonKey, setAnonKey] = useState("");
  const [connected, setConnected] = useState(false);
  const [editingDb, setEditingDb] = useState(false);
  const [dbError, setDbError] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [signedInAs, setSignedInAs] = useState<string | null>(null);
  const [loginError, setLoginError] = useState("");
  const [busy, setBusy] = useState(false);

  const refreshSession = async () => {
    const { data } = (await getSupabaseClient()?.auth.getSession()) ?? {};
    setSignedInAs(data?.session?.user.email ?? null);
  };

  useEffect(() => {
    const load = async () => {
      setUrl(localStorage.getItem("talentRadar_supabaseUrl") || "");
      setAnonKey(localStorage.getItem("talentRadar_supabaseAnonKey") || "");
      setConnected(Boolean(getSupabaseClient()));
      await refreshSession();
      setReady(true);
    };
    load();
  }, []);

  const connect = async (e: FormEvent) => {
    e.preventDefault();
    const problem = getAnonKeyProblem(anonKey.trim());
    setDbError(problem ?? "");
    if (problem) return;
    const cleanUrl = url.trim().replace(/\/+$/, "");
    initSupabaseClient(cleanUrl, anonKey.trim());
    setUrl(cleanUrl);
    setConnected(true);
    setEditingDb(false);
    await refreshSession();
  };

  const login = async (e: FormEvent) => {
    e.preventDefault();
    setLoginError("");
    setBusy(true);
    const { error } = await getSupabaseClient()!.auth.signInWithPassword({ email: email.trim(), password });
    setPassword("");
    setBusy(false);
    if (error) setLoginError(describeLoginError(error.message));
    else await refreshSession();
  };

  const logout = async () => {
    await getSupabaseClient()?.auth.signOut();
    await refreshSession();
  };

  return (
    <div className="wrap narrow">
      <div className="page-head">
        <h1>Kurulum</h1>
        <p>Herkes kendi kopyasını kurar, böylece ayarların ve CV&apos;n yalnızca senin hesaplarında durur.</p>
      </div>

      {ready && (
        <ol className="guide">
          <li>
            <h2>Hesaplarını hazırla</h2>
            {signedInAs ? (
              <p style={{ marginTop: 10 }}>Bunu yapmışsın. Gerekirse <a href={GUIDE_URL} target="_blank" rel="noopener noreferrer">rehbere</a> dönebilirsin.</p>
            ) : (
              <>
                <p style={{ marginBlock: "10px 16px" }}>
                  GitHub&apos;daki rehberi adım adım izle. Bitirince elinde şunlar olacak:
                </p>
                <ul>
                  <li>GitHub&apos;da projenin sana ait bir kopyası</li>
                  <li>Supabase&apos;te ayarlarının duracağı veritabanı ve kendi hesabın</li>
                  <li>Telegram&apos;da sana mesaj atacak bot</li>
                  <li>İstersen yapay zeka için Gemini anahtarı</li>
                </ul>
                <p className="actions" style={{ marginTop: 20 }}>
                  <a href={GUIDE_URL} target="_blank" rel="noopener noreferrer" className="button">Kurulum rehberini aç</a>
                </p>
              </>
            )}
          </li>

          <li>
            <h2>Siteyi veritabanına bağla</h2>
            {connected && !editingDb ? (
              <p className="saved-row">
                <span>Bağlı: {url.replace(/^https?:\/\//, "")}</span>
                <button type="button" className="link" onClick={() => setEditingDb(true)}>Değiştir</button>
              </p>
            ) : (
              <form onSubmit={connect}>
                <div className="field">
                  <label htmlFor="db-url">Project URL</label>
                  <input id="db-url" type="url" required placeholder="https://proje-kodun.supabase.co" value={url} onChange={(e) => setUrl(e.target.value)} />
                </div>
                <div className="field">
                  <label htmlFor="db-key">Publishable (anon) anahtar</label>
                  <p className="hint">Secret veya service_role anahtarını buraya girme.</p>
                  <input id="db-key" type="text" required autoComplete="off" spellCheck={false} value={anonKey} onChange={(e) => setAnonKey(e.target.value)} />
                </div>
                {dbError && <p className="notice error" role="alert" style={{ marginTop: 14 }}>{dbError}</p>}
                <p className="actions" style={{ marginTop: 18 }}>
                  <button type="submit" className="button">Bağla</button>
                  {editingDb && <button type="button" className="link" onClick={() => setEditingDb(false)}>Vazgeç</button>}
                </p>
                <p className="hint" style={{ marginTop: 10 }}>Bu bilgiler yalnızca bu tarayıcıda saklanır.</p>
              </form>
            )}
          </li>

          <li>
            <h2>Giriş yap</h2>
            {signedInAs ? (
              <p className="saved-row">
                <span>Giriş yapıldı: {signedInAs}</span>
                <button type="button" className="link" onClick={logout}>Çıkış yap</button>
              </p>
            ) : !connected ? (
              <p style={{ marginTop: 10 }}>Önce yukarıdan veritabanını bağla.</p>
            ) : (
              <form onSubmit={login}>
                <p style={{ marginTop: 10 }}>Supabase&apos;te kendin için açtığın hesabın e-postası ve şifresi.</p>
                <div className="field">
                  <label htmlFor="login-email">E-posta</label>
                  <input id="login-email" type="email" required autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
                </div>
                <div className="field">
                  <label htmlFor="login-password">Şifre</label>
                  <input id="login-password" type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
                </div>
                {loginError && <p className="notice error" role="alert" style={{ marginTop: 14 }}>{loginError}</p>}
                <p style={{ marginTop: 18 }}>
                  <button type="submit" className="button" disabled={busy}>{busy ? "Giriş yapılıyor…" : "Giriş yap"}</button>
                </p>
              </form>
            )}
          </li>

          <li>
            <h2>Ne aradığını yaz</h2>
            <p style={{ marginBlock: "10px 18px" }}>Pozisyonları, şehirleri ve bildirimin nereye geleceğini seç.</p>
            <Link href="/dashboard/#ayarlar" className={signedInAs ? "button" : "button secondary"}>Ayarları aç</Link>
          </li>
        </ol>
      )}
    </div>
  );
}
