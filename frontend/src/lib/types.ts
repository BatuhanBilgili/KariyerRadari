// ============================================
// KariyerRadarı — TypeScript Type Definitions
// ============================================

export type NotificationMethod = "telegram" | "email" | "both";
export type WorkType = "remote" | "hybrid" | "onsite";
export type Platform = "linkedin" | "indeed" | "itu" | "bogazici";

export interface JobListing {
  id: string;
  platform: Platform;
  title: string;
  company: string | null;
  location: string | null;
  work_type: WorkType | "unknown";
  url: string | null;
  description: string | null;
  ai_summary: string | null;
  external_id: string | null;
  posted_at: string | null;
  scraped_at: string;
}

// Ekranda görünen adlar
export const PLATFORM_NAMES: Record<Platform, string> = {
  linkedin: "LinkedIn",
  indeed: "Indeed",
  itu: "İTÜ Arı Teknokent",
  bogazici: "Boğaziçi Kariyer",
};

export const WORK_TYPE_NAMES: Record<WorkType, string> = {
  remote: "Uzaktan",
  hybrid: "Hibrit",
  onsite: "Ofis",
};

// Popüler arama önerileri
export const POPULAR_KEYWORDS = [
  "Software Engineer",
  "Yazılım Mühendisi",
  "Yazılım Geliştirici",
  "Computer Engineer",
  "Bilgisayar Mühendisi",
  "Data Scientist",
  "Veri Bilimcisi",
  "Veri Bilimi",
  "Data Analyst",
  "Veri Analisti",
  "Business Analyst",
  "İş Analisti",
  "Machine Learning Engineer",
  "Yapay Zeka Mühendisi",
  "Frontend Developer",
  "Backend Developer",
  "Full Stack Developer",
  "DevOps Engineer",
  "Product Manager",
  "UI/UX Designer",
  "Electrical Engineer",
  "Elektrik Elektronik Mühendisi",
  "Embedded Systems Engineer",
];

// Timezone listesi (popüler)
export const TIMEZONES = [
  "Europe/Istanbul",
  "Europe/London",
  "Europe/Berlin",
  "Europe/Paris",
  "America/New_York",
  "America/Los_Angeles",
  "America/Chicago",
  "Asia/Dubai",
  "Asia/Tokyo",
  "Asia/Shanghai",
  "Australia/Sydney",
];
