import { getSupabaseClient } from "./supabase";
import type { JobListing } from "./types";

export interface SentJob extends JobListing {
  sent_at: string;
}

const LIMIT = 200;

/** Kullanıcıya gönderilen son ilanlar, yeniden eskiye. Giriş yapılmadıysa null. */
export async function fetchSentJobs(): Promise<SentJob[] | null> {
  const supabase = getSupabaseClient();
  const { data: auth } = (await supabase?.auth.getSession()) ?? {};
  if (!supabase || !auth?.session) return null;

  const { data, error } = await supabase
    .from("sent_notifications")
    .select("sent_at, job_listings(*)")
    .order("sent_at", { ascending: false })
    .limit(LIMIT);
  if (error) throw new Error(`İlanlar okunamadı: ${error.message}`);

  // Aynı ilan hem Telegram hem e-posta için kayıtlıysa bir kez gösterilir
  const jobs = new Map<string, SentJob>();
  for (const row of data as unknown as { sent_at: string; job_listings: JobListing | null }[]) {
    const job = row.job_listings;
    if (job && !jobs.has(job.id)) jobs.set(job.id, { ...job, sent_at: row.sent_at });
  }
  return [...jobs.values()];
}

export async function fetchJob(id: string): Promise<JobListing | null> {
  const { data } =
    (await getSupabaseClient()?.from("job_listings").select("*").eq("id", id).maybeSingle()) ?? {};
  return (data as JobListing | null | undefined) ?? null;
}

/** İlan bağlantısı dışarıdan gelir; yalnızca http(s) adresleri bağlantı olarak kullanılır. */
export function safeUrl(url: string | null | undefined): string | undefined {
  return url && /^https?:\/\//i.test(url) ? url : undefined;
}
