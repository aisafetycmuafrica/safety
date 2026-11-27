/**
 * SafetyPulse API client.
 *
 * Fetches data from the FastAPI backend.
 */

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface Paper {
  id: number;
  title: string;
  authors: string;
  abstract?: string;
  date: string;
  source: string;
  venue: string;
  status: string;
  tags: string[];
  link: string;
  pdf_link?: string;
  citations: number;
}

export interface Conference {
  id: number;
  name: string;
  deadline?: string;
  event_date?: string;
  location?: string;
  topics: string[];
  type: string;
  link?: string;
  status: string;
}

export interface NewsItem {
  id: number;
  title: string;
  source: string;
  date: string;
  category: string;
  summary?: string;
  link: string;
}

export interface Job {
  id: number;
  title: string;
  organization: string;
  location?: string;
  type: string;
  deadline?: string;
  link: string;
}

export interface PolicyUpdate {
  id: number;
  title: string;
  jurisdiction: string;
  region: string;
  date: string;
  summary?: string;
  link: string;
  status: string;
}

export interface Fellowship {
  id: number;
  title: string;
  organization: string;
  location?: string;
  type: string;
  deadline?: string;
  description?: string;
  link: string;
}

export interface Organization {
  id: number;
  name: string;
  type: string;
  focus?: string;
  location?: string;
  description?: string;
  link?: string;
}

export interface Stats {
  papers_total: number;
  papers_this_week: number;
  conferences_upcoming: number;
  jobs_active: number;
  fellowships_active: number;
  news_recent: number;
  policy_updates: number;
  organizations: number;
}

async function fetchAPI<T>(endpoint: string, params?: Record<string, string>): Promise<T> {
  const url = new URL(`${API_URL}${endpoint}`);
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v) url.searchParams.set(k, v);
    });
  }

  const res = await fetch(url.toString(), {
    next: { revalidate: 300 }, // Cache for 5 minutes
  });

  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }

  return res.json();
}

export interface DateRange {
  date_from?: string; // YYYY-MM-DD
  date_to?: string;   // YYYY-MM-DD
}

export const api = {
  getPapers: (tag?: string, source?: string, dates?: DateRange) =>
    fetchAPI<{ papers: Paper[]; total: number }>("/api/papers", {
      tag: tag || "", source: source || "",
      date_from: dates?.date_from || "", date_to: dates?.date_to || "",
    }),

  getConferences: (type?: string, dates?: DateRange) =>
    fetchAPI<{ conferences: Conference[] }>("/api/conferences", {
      conf_type: type || "",
      date_from: dates?.date_from || "", date_to: dates?.date_to || "",
    }),

  getNews: (category?: string, dates?: DateRange) =>
    fetchAPI<{ news: NewsItem[] }>("/api/news", {
      category: category || "",
      date_from: dates?.date_from || "", date_to: dates?.date_to || "",
    }),

  getJobs: (type?: string, dates?: DateRange) =>
    fetchAPI<{ jobs: Job[] }>("/api/jobs", {
      job_type: type || "",
      date_from: dates?.date_from || "", date_to: dates?.date_to || "",
    }),

  getFellowships: (dates?: DateRange) =>
    fetchAPI<{ fellowships: Fellowship[] }>("/api/fellowships", {
      date_from: dates?.date_from || "", date_to: dates?.date_to || "",
    }),

  getPolicy: (region?: string, dates?: DateRange) =>
    fetchAPI<{ policy: PolicyUpdate[] }>("/api/policy", {
      region: region || "",
      date_from: dates?.date_from || "", date_to: dates?.date_to || "",
    }),

  getOrganizations: (type?: string) =>
    fetchAPI<{ organizations: Organization[] }>("/api/organizations", { org_type: type || "" }),

  getStats: () => fetchAPI<Stats>("/api/stats"),

  triggerScrape: () =>
    fetch(`${API_URL}/api/scrape`, { method: "POST" }).then((r) => r.json()),
};
