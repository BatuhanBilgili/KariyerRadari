// Ayarlar ve CV: tarayıcıda (localStorage) ve giriş yapıldıysa kullanıcının
// kendi veritabanında saklanır. İkisi farklıysa veritabanındaki geçerlidir.

import { getSupabaseClient } from "./supabase";
import type { NotificationMethod, Platform, WorkType } from "./types";

export interface Profile {
  email: string;
  telegram_chat_id: string;
  notification_method: NotificationMethod;
  notification_time: string;
  timezone: string;
  search_keywords: string[];
  locations: string[];
  fetch_all_univ: boolean;
  experience_levels: string[];
  remote_global: boolean;
  work_types: WorkType[];
  platforms: Platform[];
  github_url: string;
  kaggle_url: string;
  linkedin_url: string;
  old_cv_text: string;
  gemini_api_key: string;
}

export const DEFAULT_PROFILE: Profile = {
  email: "",
  telegram_chat_id: "",
  notification_method: "telegram",
  notification_time: "09:00",
  timezone: "Europe/Istanbul",
  search_keywords: [],
  locations: [],
  fetch_all_univ: false,
  experience_levels: [],
  remote_global: false,
  work_types: ["remote", "hybrid", "onsite"],
  platforms: ["linkedin"],
  github_url: "",
  kaggle_url: "",
  linkedin_url: "",
  old_cv_text: "",
  gemini_api_key: "",
};

const STORAGE_KEYS: Record<keyof Profile, string> = {
  email: "tr_email",
  telegram_chat_id: "tr_telegram_chat_id",
  notification_method: "tr_notif_method",
  notification_time: "tr_notif_time",
  timezone: "tr_timezone",
  search_keywords: "tr_keywords",
  locations: "tr_locations",
  fetch_all_univ: "tr_fetch_all_univ",
  experience_levels: "tr_experience_levels",
  remote_global: "tr_remote_global",
  work_types: "tr_work_types",
  platforms: "tr_platforms",
  github_url: "tr_github_url",
  kaggle_url: "tr_kaggle_url",
  linkedin_url: "tr_linkedin_url",
  old_cv_text: "tr_old_cv_text",
  gemini_api_key: "tr_gemini_api_key",
};

const FIELDS = Object.keys(STORAGE_KEYS) as (keyof Profile)[];

/** Bilinen alanları alır; boş (null) gelenlerin yerine varsayılanı koyar. */
function toProfile(values: Partial<Record<keyof Profile, unknown>>): Profile {
  return Object.fromEntries(
    FIELDS.map((field) => [field, values[field] ?? DEFAULT_PROFILE[field]])
  ) as unknown as Profile;
}

export function readLocalProfile(): Profile {
  const values: Partial<Record<keyof Profile, unknown>> = {};
  for (const field of FIELDS) {
    const raw = localStorage.getItem(STORAGE_KEYS[field]);
    if (raw === null) continue;
    if (typeof DEFAULT_PROFILE[field] === "string") {
      values[field] = raw;
      continue;
    }
    try {
      values[field] = JSON.parse(raw);
    } catch {
      // Bozuk kayıt yok sayılır, varsayılan kullanılır
    }
  }
  return toProfile(values);
}

export function writeLocalProfile(profile: Profile): void {
  for (const field of FIELDS) {
    const value = profile[field];
    localStorage.setItem(
      STORAGE_KEYS[field],
      typeof value === "string" ? value : JSON.stringify(value)
    );
  }
}

async function getUserId(): Promise<string | null> {
  const { data } = (await getSupabaseClient()?.auth.getSession()) ?? {};
  return data?.session?.user.id ?? null;
}

export async function loadProfile(): Promise<{ profile: Profile; signedIn: boolean }> {
  const local = readLocalProfile();
  const userId = await getUserId();
  if (!userId) return { profile: local, signedIn: false };

  const { data, error } = await getSupabaseClient()!
    .from("users")
    .select(FIELDS.join(","))
    .eq("id", userId)
    .maybeSingle();
  if (error) throw new Error(`Ayarların veritabanından okunamadı: ${error.message}`);
  if (!data) return { profile: local, signedIn: true };

  const profile = toProfile(data as Partial<Record<keyof Profile, unknown>>);
  writeLocalProfile(profile);
  return { profile, signedIn: true };
}

/** Tarayıcıya ve giriş yapıldıysa veritabanına kaydeder. */
export async function saveProfile(profile: Profile): Promise<"database" | "browser"> {
  writeLocalProfile(profile);
  const userId = await getUserId();
  if (!userId) return "browser";

  const row = Object.fromEntries(FIELDS.map((f) => [f, profile[f] === "" ? null : profile[f]]));
  // Satır, giriş yapan hesaba aittir (RLS: auth.uid() = users.id)
  const { error } = await getSupabaseClient()!.from("users").upsert({ id: userId, ...row });
  if (error) throw new Error(`Veritabanına kaydedilemedi: ${error.message}`);
  return "database";
}
