-- ============================================
-- KariyerRadarı — 002: Kullanıcı verisini koru, bildirim saatini uygula
--
-- Veritabanını 001'in eski haliyle kuranlar bu dosyayı SQL Editor'de çalıştırmalı.
-- Tekrar çalıştırmak zararsızdır.
-- ============================================

BEGIN;

-- Eski kurallar, anon key'i bilen herkese e-posta, CV ve API key'leri açıyordu.
DROP POLICY IF EXISTS "Users can view all data" ON users;
DROP POLICY IF EXISTS "Users can update data" ON users;
DROP POLICY IF EXISTS "Users can insert data" ON users;
DROP POLICY IF EXISTS "Users can view own row" ON users;
DROP POLICY IF EXISTS "Users can update own row" ON users;
DROP POLICY IF EXISTS "Users can insert own row" ON users;

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE job_listings ENABLE ROW LEVEL SECURITY;
ALTER TABLE sent_notifications ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own row" ON users
    FOR SELECT TO authenticated USING (auth.uid() = id);

CREATE POLICY "Users can update own row" ON users
    FOR UPDATE TO authenticated USING (auth.uid() = id) WITH CHECK (auth.uid() = id);

CREATE POLICY "Users can insert own row" ON users
    FOR INSERT TO authenticated WITH CHECK (auth.uid() = id);

-- İlanlar da yalnızca giriş yapan kullanıcıya görünsün.
DROP POLICY IF EXISTS "Job listings are viewable by everyone" ON job_listings;
DROP POLICY IF EXISTS "Signed-in users can view job listings" ON job_listings;
CREATE POLICY "Signed-in users can view job listings" ON job_listings
    FOR SELECT TO authenticated USING (true);

ALTER FUNCTION update_updated_at_column() SET search_path = '';

-- Bildirim saati için: en son ne zaman bildirim gönderildi?
ALTER TABLE users ADD COLUMN IF NOT EXISTS last_notified_at TIMESTAMPTZ;

-- Eski satır giriş hesabına bağlanırken gönderim geçmişi de taşınsın.
ALTER TABLE sent_notifications DROP CONSTRAINT IF EXISTS sent_notifications_user_id_fkey;
ALTER TABLE sent_notifications ADD CONSTRAINT sent_notifications_user_id_fkey
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE;

-- Tablo izinleri: giriş yapmamış ziyaretçinin (anon) hiçbir tabloya erişimi yoktur.
-- Yeni Supabase projelerinde izinler otomatik verilmediği için hepsi açıkça yazılır.
-- Hangi satırların görülebileceğini yine RLS kuralları belirler.
REVOKE ALL ON users, job_listings, sent_notifications FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON users TO authenticated;
GRANT SELECT ON job_listings, sent_notifications TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON users, job_listings, sent_notifications TO service_role;

COMMIT;

-- ============================================
-- ESKİ KAYDINIZI HESABINIZA BAĞLAMA (bir kez, elle)
--
-- 1. Authentication > Users > Add user ile hesabınızı oluşturun.
-- 2. Eski kaydınızın id'sini bulun:
--      SELECT id, email, telegram_chat_id, created_at FROM users;
-- 3. İki değeri doldurup çalıştırın:
--      UPDATE users
--      SET id = (SELECT id FROM auth.users WHERE email = 'GIRIS_EPOSTANIZ')
--      WHERE id = 'ESKI_ID';
-- ============================================
