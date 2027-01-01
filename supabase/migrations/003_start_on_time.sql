-- ============================================
-- KariyerRadarı — 003: Taramayı bildirim saatinde başlat (isteğe bağlı)
--
-- GitHub'ın zamanlayıcısı saatlerce gecikebilir. Bu dosya, bildirim saati gelince
-- GitHub'daki taramayı buradan başlatır. GitHub'ın kendi zamanlayıcısı yedek kalır.
--
-- Önce Vault'a iki kayıt eklenmeli (KURULUM.md, Adım 9):
--   github_repo   kullanıcı-adın/KariyerRadari
--   github_token  GitHub anahtarı
-- Anahtarı bu dosyaya yazmayın. Tekrar çalıştırmak zararsızdır.
-- ============================================

CREATE EXTENSION IF NOT EXISTS pg_cron WITH SCHEMA pg_catalog;
CREATE EXTENSION IF NOT EXISTS pg_net WITH SCHEMA extensions;

-- API'den erişilemeyen şema
CREATE SCHEMA IF NOT EXISTS private;
REVOKE ALL ON SCHEMA private FROM PUBLIC;

-- GitHub'daki taramayı başlatır. Saati gelmemiş kullanıcıya bildirim gitmez (force = false).
CREATE OR REPLACE FUNCTION private.start_scan()
RETURNS BIGINT AS $$
DECLARE
    repo TEXT;
    token TEXT;
BEGIN
    SELECT btrim(decrypted_secret, E' \n\r\t/') INTO repo
        FROM vault.decrypted_secrets WHERE name = 'github_repo';
    SELECT btrim(decrypted_secret, E' \n\r\t') INTO token
        FROM vault.decrypted_secrets WHERE name = 'github_token';

    IF coalesce(repo, '') = '' OR coalesce(token, '') = '' THEN
        RAISE EXCEPTION 'Vault''ta github_repo veya github_token kaydı yok.';
    END IF;

    RETURN net.http_post(
        url := 'https://api.github.com/repos/' || repo
            || '/actions/workflows/scrape-and-notify.yml/dispatches',
        body := '{"ref": "main", "inputs": {"force": "false"}}'::jsonb,
        headers := jsonb_build_object(
            'Authorization', 'Bearer ' || token,
            'Accept', 'application/vnd.github+json',
            'Content-Type', 'application/json',
            'User-Agent', 'pg_net'
        ),
        timeout_milliseconds := 10000
    );
END;
$$ LANGUAGE plpgsql SET search_path = '';

-- Son 5 dakika içinde bildirim saati gelmiş ve henüz bildirim almamış kullanıcı var mı?
-- Görev 5 dakikada bir çalıştığı için her bildirim saati yalnızca bir kez yakalanır.
CREATE OR REPLACE FUNCTION private.is_scan_due(at_time TIMESTAMPTZ DEFAULT now())
RETURNS BOOLEAN AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.users u
        CROSS JOIN LATERAL (
            SELECT mod(
                1440 + (extract(epoch FROM (date_trunc('minute', at_time) AT TIME ZONE u.timezone)::time
                    - u.notification_time::time) / 60)::int,
                1440
            ) AS minutes_passed
        ) t
        WHERE t.minutes_passed < 5
          AND (u.last_notified_at IS NULL
               OR u.last_notified_at < date_trunc('minute', at_time) - make_interval(mins => t.minutes_passed))
    );
$$ LANGUAGE sql STABLE SET search_path = '';

REVOKE ALL ON FUNCTION private.start_scan() FROM PUBLIC;
REVOKE ALL ON FUNCTION private.is_scan_due(TIMESTAMPTZ) FROM PUBLIC;

-- Aynı adla yeniden eklemek eski görevin yerine geçer
SELECT cron.schedule(
    'kariyerradari-tarama', '*/5 * * * *',
    'SELECT private.start_scan() WHERE private.is_scan_due()'
);

-- Görev geçmişi kendiliğinden silinmez; veritabanı şişmesin
SELECT cron.schedule(
    'kariyerradari-gecmis-temizligi', '40 3 * * *',
    $$DELETE FROM cron.job_run_details
      WHERE end_time < now() - interval '3 days'
        AND jobid IN (SELECT jobid FROM cron.job WHERE jobname LIKE 'kariyerradari-%')$$
);

-- ============================================
-- KAPATMA
--   SELECT cron.unschedule('kariyerradari-tarama');
--   SELECT cron.unschedule('kariyerradari-gecmis-temizligi');
-- ============================================
