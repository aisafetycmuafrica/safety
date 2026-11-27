"use client";

import { useState, useEffect } from "react";
import { api, Paper, Conference, NewsItem, Job, Fellowship, PolicyUpdate, Organization, Stats, DateRange } from "@/lib/api";

const TAB_IDS = ["dashboard", "papers", "conferences", "news", "jobs", "fellowships", "policy", "orgs"] as const;
type TabId = (typeof TAB_IDS)[number];

const TAB_LABELS: Record<TabId, string> = {
  dashboard: "Overview",
  papers: "Papers",
  conferences: "Conferences",
  news: "News",
  jobs: "Jobs",
  fellowships: "Fellowships",
  policy: "Policy",
  orgs: "Organizations",
};

/* ───── helpers ───── */

function relativeDate(iso: string) {
  const d = new Date(iso);
  const now = new Date();
  const diff = Math.floor((now.getTime() - d.getTime()) / 86400000);
  if (diff === 0) return "Today";
  if (diff === 1) return "Yesterday";
  if (diff < 7) return `${diff}d ago`;
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

function tagColor(tag: string) {
  const colors: Record<string, string> = {
    alignment: "#6366f1",
    interpretability: "#8b5cf6",
    robustness: "#0ea5e9",
    governance: "#f59e0b",
    evaluation: "#10b981",
    security: "#ef4444",
    ethics: "#ec4899",
  };
  return colors[tag.toLowerCase()] || "var(--text-tertiary)";
}

/* ───── card components ───── */

function PaperCard({ p }: { p: Paper }) {
  return (
    <a href={p.link} target="_blank" rel="noopener noreferrer" className="card block">
      <div className="flex items-start justify-between gap-3 mb-1.5">
        <h3 className="text-sm font-semibold leading-snug" style={{ color: "var(--text-primary)" }}>
          {p.title}
        </h3>
        {p.citations > 0 && (
          <span className="badge shrink-0" title="Citations">{p.citations} cit.</span>
        )}
      </div>
      <p className="text-xs mb-2" style={{ color: "var(--text-secondary)" }}>
        {p.authors?.slice(0, 80)}{p.authors?.length > 80 ? "…" : ""}
      </p>
      {p.abstract && (
        <p className="text-xs mb-2 leading-relaxed" style={{ color: "var(--text-tertiary)" }}>
          {p.abstract.slice(0, 200)}{p.abstract.length > 200 ? "…" : ""}
        </p>
      )}
      <div className="flex items-center gap-2 flex-wrap">
        <span className="badge">{p.source}</span>
        <span className="badge">{p.venue}</span>
        {(p.tags || []).slice(0, 3).map((t) => (
          <span key={t} className="badge" style={{ color: tagColor(t), borderColor: tagColor(t) + "44" }}>
            {t}
          </span>
        ))}
        <span className="ml-auto text-xs" style={{ color: "var(--text-tertiary)" }}>
          {relativeDate(p.date)}
        </span>
      </div>
    </a>
  );
}

function ConfCard({ c }: { c: Conference }) {
  const isPast = c.deadline && new Date(c.deadline) < new Date();
  return (
    <a href={c.link || "#"} target="_blank" rel="noopener noreferrer" className="card block">
      <div className="flex items-start justify-between gap-3 mb-1">
        <h3 className="text-sm font-semibold" style={{ color: "var(--text-primary)" }}>{c.name}</h3>
        <span className="badge" style={{
          background: isPast ? "var(--bg-surface-2)" : "var(--accent-light)",
          color: isPast ? "var(--text-tertiary)" : "var(--accent)",
        }}>
          {isPast ? "Closed" : c.status}
        </span>
      </div>
      <div className="flex items-center gap-3 text-xs" style={{ color: "var(--text-secondary)" }}>
        {c.deadline && <span>Deadline: {new Date(c.deadline).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}</span>}
        {c.location && <span>📍 {c.location}</span>}
        <span className="badge">{c.type}</span>
      </div>
      {c.topics?.length > 0 && (
        <div className="flex gap-1.5 flex-wrap mt-2">
          {c.topics.slice(0, 4).map((t) => (
            <span key={t} className="badge">{t}</span>
          ))}
        </div>
      )}
    </a>
  );
}

function NewsCard({ n }: { n: NewsItem }) {
  return (
    <a href={n.link} target="_blank" rel="noopener noreferrer" className="card block">
      <div className="flex items-start justify-between gap-3 mb-1">
        <h3 className="text-sm font-semibold" style={{ color: "var(--text-primary)" }}>{n.title}</h3>
        <span className="badge">{n.category}</span>
      </div>
      {n.summary && (
        <p className="text-xs mb-2 leading-relaxed" style={{ color: "var(--text-tertiary)" }}>
          {n.summary.slice(0, 180)}{n.summary.length > 180 ? "…" : ""}
        </p>
      )}
      <div className="flex items-center gap-2 text-xs" style={{ color: "var(--text-secondary)" }}>
        <span className="font-medium">{n.source}</span>
        <span>·</span>
        <span>{relativeDate(n.date)}</span>
      </div>
    </a>
  );
}

function JobCard({ j }: { j: Job }) {
  return (
    <a href={j.link} target="_blank" rel="noopener noreferrer" className="card block">
      <h3 className="text-sm font-semibold mb-1" style={{ color: "var(--text-primary)" }}>{j.title}</h3>
      <div className="flex items-center gap-2 text-xs" style={{ color: "var(--text-secondary)" }}>
        <span className="font-medium">{j.organization}</span>
        {j.location && <><span>·</span><span>{j.location}</span></>}
      </div>
      <div className="flex items-center gap-2 mt-2">
        <span className="badge">{j.type}</span>
        {j.deadline && <span className="text-xs" style={{ color: "var(--text-tertiary)" }}>Deadline: {j.deadline}</span>}
      </div>
    </a>
  );
}

function FellowshipCard({ f }: { f: Fellowship }) {
  return (
    <a href={f.link} target="_blank" rel="noopener noreferrer" className="card block">
      <div className="flex items-start justify-between gap-3 mb-1">
        <h3 className="text-sm font-semibold" style={{ color: "var(--text-primary)" }}>{f.title}</h3>
        <span className="badge" style={{ color: "var(--accent-2)", borderColor: "var(--accent-2)" + "44" }}>Fellowship</span>
      </div>
      {f.description && (
        <p className="text-xs mb-2 leading-relaxed" style={{ color: "var(--text-tertiary)" }}>
          {f.description.slice(0, 200)}{f.description.length > 200 ? "…" : ""}
        </p>
      )}
      <div className="flex items-center gap-2 text-xs" style={{ color: "var(--text-secondary)" }}>
        <span className="font-medium">{f.organization}</span>
        {f.location && <><span>·</span><span>{f.location}</span></>}
      </div>
      {f.deadline && (
        <div className="mt-2 text-xs" style={{ color: "var(--warning)" }}>
          Deadline: {f.deadline}
        </div>
      )}
    </a>
  );
}

function PolicyCard({ p }: { p: PolicyUpdate }) {
  return (
    <a href={p.link} target="_blank" rel="noopener noreferrer" className="card block">
      <div className="flex items-start justify-between gap-3 mb-1">
        <h3 className="text-sm font-semibold" style={{ color: "var(--text-primary)" }}>{p.title}</h3>
        <span className="badge">{p.region?.toUpperCase()}</span>
      </div>
      {p.summary && (
        <p className="text-xs mb-2 leading-relaxed" style={{ color: "var(--text-tertiary)" }}>
          {p.summary.slice(0, 180)}{p.summary.length > 180 ? "…" : ""}
        </p>
      )}
      <div className="flex items-center gap-2 text-xs" style={{ color: "var(--text-secondary)" }}>
        <span>{p.jurisdiction}</span>
        <span>·</span>
        <span>{relativeDate(p.date)}</span>
        <span className="badge ml-auto">{p.status}</span>
      </div>
    </a>
  );
}

function OrgCard({ o }: { o: Organization }) {
  return (
    <a href={o.link || "#"} target="_blank" rel="noopener noreferrer" className="card block">
      <div className="flex items-start justify-between gap-3 mb-1">
        <h3 className="text-sm font-semibold" style={{ color: "var(--text-primary)" }}>{o.name}</h3>
        <span className="badge">{o.type}</span>
      </div>
      {o.description && (
        <p className="text-xs mb-2 leading-relaxed" style={{ color: "var(--text-tertiary)" }}>
          {o.description.slice(0, 160)}{o.description.length > 160 ? "…" : ""}
        </p>
      )}
      <div className="flex items-center gap-2 text-xs" style={{ color: "var(--text-secondary)" }}>
        {o.focus && <span>{o.focus}</span>}
        {o.location && <><span>·</span><span>📍 {o.location}</span></>}
      </div>
    </a>
  );
}

/* ───── stat tile ───── */

function StatTile({ label, value }: { label: string; value: number }) {
  return (
    <div className="card flex flex-col items-center justify-center py-5">
      <span className="text-2xl font-bold font-display" style={{ color: "var(--accent)" }}>
        {value}
      </span>
      <span className="text-xs mt-1" style={{ color: "var(--text-secondary)" }}>{label}</span>
    </div>
  );
}

/* ───── main page ───── */

export default function Home() {
  const [activeTab, setActiveTab] = useState<TabId>("dashboard");
  const [searchQuery, setSearchQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [appliedDates, setAppliedDates] = useState<DateRange>({});

  const [stats, setStats] = useState<Stats | null>(null);
  const [papers, setPapers] = useState<Paper[]>([]);
  const [conferences, setConferences] = useState<Conference[]>([]);
  const [news, setNews] = useState<NewsItem[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [fellowships, setFellowships] = useState<Fellowship[]>([]);
  const [policy, setPolicy] = useState<PolicyUpdate[]>([]);
  const [orgs, setOrgs] = useState<Organization[]>([]);

  async function loadAll(dates: DateRange = {}) {
    setLoading(true);
    setError(null);
    try {
      const [statsRes, papersRes, confsRes, newsRes, jobsRes, fellowshipsRes, policyRes, orgsRes] =
        await Promise.all([
          api.getStats(),
          api.getPapers(undefined, undefined, dates),
          api.getConferences(undefined, dates),
          api.getNews(undefined, dates),
          api.getJobs(undefined, dates),
          api.getFellowships(dates),
          api.getPolicy(undefined, dates),
          api.getOrganizations(),
        ]);
      setStats(statsRes);
      setPapers(papersRes.papers);
      setConferences(confsRes.conferences);
      setNews(newsRes.news);
      setJobs(jobsRes.jobs);
      setFellowships(fellowshipsRes.fellowships);
      setPolicy(policyRes.policy);
      setOrgs(orgsRes.organizations);
    } catch (e: any) {
      setError(e.message || "Failed to connect to backend");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadAll(); }, []);

  function applyDateFilter() {
    const dates: DateRange = {};
    if (dateFrom) dates.date_from = dateFrom;
    if (dateTo) dates.date_to = dateTo;
    setAppliedDates(dates);
    loadAll(dates);
  }

  function clearDateFilter() {
    setDateFrom("");
    setDateTo("");
    setAppliedDates({});
    loadAll({});
  }

  /* Quick date preset helpers */
  function setPreset(days: number) {
    const to = new Date();
    const from = new Date();
    from.setDate(from.getDate() - days);
    const fmt = (d: Date) => d.toISOString().slice(0, 10);
    setDateFrom(fmt(from));
    setDateTo(fmt(to));
    const dates = { date_from: fmt(from), date_to: fmt(to) };
    setAppliedDates(dates);
    loadAll(dates);
  }

  const tabCounts: Partial<Record<TabId, number>> = {
    papers: papers.length,
    conferences: conferences.length,
    news: news.length,
    jobs: jobs.length,
    fellowships: fellowships.length,
    policy: policy.length,
    orgs: orgs.length,
  };

  /* ── search filter ── */
  const q = searchQuery.toLowerCase().trim();
  const filteredPapers = q ? papers.filter((p) => p.title.toLowerCase().includes(q) || p.authors?.toLowerCase().includes(q)) : papers;
  const filteredConfs = q ? conferences.filter((c) => c.name.toLowerCase().includes(q)) : conferences;
  const filteredNews = q ? news.filter((n) => n.title.toLowerCase().includes(q) || n.source.toLowerCase().includes(q)) : news;
  const filteredJobs = q ? jobs.filter((j) => j.title.toLowerCase().includes(q) || j.organization.toLowerCase().includes(q)) : jobs;
  const filteredFellowships = q ? fellowships.filter((f) => f.title.toLowerCase().includes(q) || f.organization.toLowerCase().includes(q)) : fellowships;
  const filteredPolicy = q ? policy.filter((p) => p.title.toLowerCase().includes(q) || p.jurisdiction.toLowerCase().includes(q)) : policy;
  const filteredOrgs = q ? orgs.filter((o) => o.name.toLowerCase().includes(q) || o.focus?.toLowerCase().includes(q)) : orgs;

  /* ── tab content ── */
  function renderContent() {
    if (loading) {
      return (
        <div className="text-center py-20" style={{ color: "var(--text-tertiary)" }}>
          <div className="inline-block w-8 h-8 border-2 rounded-full animate-spin mb-3"
            style={{ borderColor: "var(--border)", borderTopColor: "var(--accent)" }} />
          <p className="text-sm">Loading data from backend…</p>
        </div>
      );
    }

    if (error) {
      return (
        <div className="text-center py-20" style={{ color: "var(--text-tertiary)" }}>
          <p className="text-lg font-display font-semibold mb-2">Could not reach backend</p>
          <p className="text-sm mb-4">{error}</p>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 rounded-md text-sm font-medium"
            style={{ background: "var(--accent)", color: "white", border: "none", cursor: "pointer" }}
          >
            Retry
          </button>
        </div>
      );
    }

    switch (activeTab) {
      case "dashboard":
        return (
          <div>
            {stats && (
              <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3 mb-8">
                <StatTile label="Papers" value={stats.papers_total} />
                <StatTile label="This Week" value={stats.papers_this_week} />
                <StatTile label="Conferences" value={stats.conferences_upcoming} />
                <StatTile label="Active Jobs" value={stats.jobs_active} />
                <StatTile label="Fellowships" value={stats.fellowships_active} />
                <StatTile label="News" value={stats.news_recent} />
                <StatTile label="Policy" value={stats.policy_updates} />
                <StatTile label="Orgs" value={stats.organizations} />
              </div>
            )}
            <h2 className="text-lg font-display font-bold mb-3" style={{ color: "var(--text-primary)" }}>
              Recent Papers
            </h2>
            <div className="grid gap-3 mb-8">
              {papers.slice(0, 5).map((p) => <PaperCard key={p.id} p={p} />)}
            </div>
            <h2 className="text-lg font-display font-bold mb-3" style={{ color: "var(--text-primary)" }}>
              Latest News
            </h2>
            <div className="grid gap-3 mb-8">
              {news.slice(0, 5).map((n) => <NewsCard key={n.id} n={n} />)}
            </div>
            <h2 className="text-lg font-display font-bold mb-3" style={{ color: "var(--text-primary)" }}>
              Upcoming Deadlines
            </h2>
            <div className="grid gap-3">
              {conferences.slice(0, 5).map((c) => <ConfCard key={c.id} c={c} />)}
            </div>
          </div>
        );

      case "papers":
        return (
          <div className="grid gap-3">
            {filteredPapers.length === 0 ? (
              <p className="text-center py-10 text-sm" style={{ color: "var(--text-tertiary)" }}>No papers found.</p>
            ) : filteredPapers.map((p) => <PaperCard key={p.id} p={p} />)}
          </div>
        );

      case "conferences":
        return (
          <div className="grid gap-3">
            {filteredConfs.length === 0 ? (
              <p className="text-center py-10 text-sm" style={{ color: "var(--text-tertiary)" }}>No conferences found.</p>
            ) : filteredConfs.map((c) => <ConfCard key={c.id} c={c} />)}
          </div>
        );

      case "news":
        return (
          <div className="grid gap-3">
            {filteredNews.length === 0 ? (
              <p className="text-center py-10 text-sm" style={{ color: "var(--text-tertiary)" }}>No news found.</p>
            ) : filteredNews.map((n) => <NewsCard key={n.id} n={n} />)}
          </div>
        );

      case "jobs":
        return (
          <div className="grid gap-3">
            {filteredJobs.length === 0 ? (
              <p className="text-center py-10 text-sm" style={{ color: "var(--text-tertiary)" }}>No jobs found.</p>
            ) : filteredJobs.map((j) => <JobCard key={j.id} j={j} />)}
          </div>
        );

      case "fellowships":
        return (
          <div className="grid gap-3">
            {filteredFellowships.length === 0 ? (
              <p className="text-center py-10 text-sm" style={{ color: "var(--text-tertiary)" }}>No fellowships found.</p>
            ) : filteredFellowships.map((f) => <FellowshipCard key={f.id} f={f} />)}
          </div>
        );

      case "policy":
        return (
          <div className="grid gap-3">
            {filteredPolicy.length === 0 ? (
              <p className="text-center py-10 text-sm" style={{ color: "var(--text-tertiary)" }}>No policy updates found.</p>
            ) : filteredPolicy.map((p) => <PolicyCard key={p.id} p={p} />)}
          </div>
        );

      case "orgs":
        return (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {filteredOrgs.length === 0 ? (
              <p className="text-center py-10 text-sm col-span-2" style={{ color: "var(--text-tertiary)" }}>No organizations found.</p>
            ) : filteredOrgs.map((o) => <OrgCard key={o.id} o={o} />)}
          </div>
        );
    }
  }

  return (
    <div className="min-h-screen" style={{ background: "var(--bg)" }}>
      {/* Header */}
      <header
        className="sticky top-0 z-50 border-b"
        style={{ background: "var(--bg-surface)", borderColor: "var(--border)" }}
      >
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center gap-5">
          <a
            href="#"
            className="flex items-center gap-2.5 no-underline"
            style={{ color: "var(--text-primary)" }}
            onClick={(e) => { e.preventDefault(); setActiveTab("dashboard"); }}
          >
            <div
              className="w-8 h-8 rounded-lg flex items-center justify-center"
              style={{ background: "linear-gradient(135deg, var(--accent), var(--accent-2))" }}
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" className="w-5 h-5">
                <path d="M3 12h4l3-9 4 18 3-9h4" />
              </svg>
            </div>
            <span className="font-display font-extrabold text-xl" style={{ letterSpacing: "-0.02em" }}>
              Safety<span style={{ color: "var(--accent)" }}>Pulse</span>
            </span>
          </a>

          <div className="flex-1 max-w-lg relative">
            <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4" style={{ color: "var(--text-tertiary)" }}
              fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
              <circle cx="11" cy="11" r="8" /><path d="m21 21-4.35-4.35" />
            </svg>
            <input
              type="text"
              placeholder="Search papers, conferences, orgs..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full px-3 py-2 pl-9 rounded-md text-sm outline-none transition-colors"
              style={{ background: "var(--bg-surface-2)", border: "1px solid var(--border)", color: "var(--text-primary)" }}
            />
          </div>

          <div className="flex items-center gap-2">
            <span
              className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold uppercase tracking-wide"
              style={{ background: error ? "var(--bg-surface-2)" : "var(--success-light)", color: error ? "var(--text-tertiary)" : "var(--success)" }}
            >
              <span className="w-1.5 h-1.5 rounded-full" style={{ background: error ? "var(--text-tertiary)" : "var(--success)", animation: error ? "none" : "pulse 2s infinite" }} />
              {error ? "Offline" : "Live"}
            </span>
          </div>
        </div>
      </header>

      {/* Nav Tabs */}
      <nav
        className="sticky top-16 z-40 border-b overflow-x-auto"
        style={{ background: "var(--bg-surface)", borderColor: "var(--border)" }}
      >
        <div className="max-w-7xl mx-auto px-6 flex gap-0">
          {TAB_IDS.map((id) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className="px-4 py-3 text-sm whitespace-nowrap transition-colors"
              style={{
                color: activeTab === id ? "var(--accent)" : "var(--text-secondary)",
                fontWeight: activeTab === id ? 600 : 500,
                background: "none",
                border: "none",
                borderBottom: activeTab === id ? "2px solid var(--accent)" : "2px solid transparent",
                cursor: "pointer",
              }}
            >
              {TAB_LABELS[id]}
              {tabCounts[id] !== undefined && (
                <span
                  className="ml-1.5 px-1.5 py-px rounded-full text-xs font-semibold"
                  style={{
                    background: activeTab === id ? "var(--accent-light)" : "var(--bg-surface-2)",
                    color: activeTab === id ? "var(--accent)" : "var(--text-tertiary)",
                    fontVariantNumeric: "tabular-nums",
                  }}
                >
                  {tabCounts[id]}
                </span>
              )}
            </button>
          ))}
        </div>
      </nav>

      {/* Date Filter Bar */}
      {activeTab !== "dashboard" && activeTab !== "orgs" && (
        <div
          className="border-b"
          style={{ background: "var(--bg-surface)", borderColor: "var(--border-subtle)" }}
        >
          <div className="max-w-7xl mx-auto px-6 py-3 flex items-center gap-3 flex-wrap">
            <span className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--text-tertiary)" }}>
              Filter by date
            </span>
            <div className="flex items-center gap-2">
              <input
                type="date"
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                className="px-2.5 py-1.5 rounded-md text-xs outline-none"
                style={{ background: "var(--bg-surface-2)", border: "1px solid var(--border)", color: "var(--text-primary)" }}
              />
              <span className="text-xs" style={{ color: "var(--text-tertiary)" }}>to</span>
              <input
                type="date"
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                className="px-2.5 py-1.5 rounded-md text-xs outline-none"
                style={{ background: "var(--bg-surface-2)", border: "1px solid var(--border)", color: "var(--text-primary)" }}
              />
              <button
                onClick={applyDateFilter}
                className="px-3 py-1.5 rounded-md text-xs font-medium"
                style={{ background: "var(--accent)", color: "white", border: "none", cursor: "pointer" }}
              >
                Apply
              </button>
              {(appliedDates.date_from || appliedDates.date_to) && (
                <button
                  onClick={clearDateFilter}
                  className="px-3 py-1.5 rounded-md text-xs font-medium"
                  style={{ background: "var(--bg-surface-2)", color: "var(--text-secondary)", border: "1px solid var(--border)", cursor: "pointer" }}
                >
                  Clear
                </button>
              )}
            </div>
            <div className="flex items-center gap-1.5 ml-auto">
              {[
                { label: "7d", days: 7 },
                { label: "30d", days: 30 },
                { label: "90d", days: 90 },
                { label: "1y", days: 365 },
              ].map((preset) => (
                <button
                  key={preset.label}
                  onClick={() => setPreset(preset.days)}
                  className="px-2.5 py-1 rounded-full text-xs font-semibold transition-colors"
                  style={{
                    background: appliedDates.date_from && dateTo &&
                      Math.round((new Date(dateTo).getTime() - new Date(dateFrom).getTime()) / 86400000) === preset.days
                      ? "var(--accent-light)" : "var(--bg-surface-2)",
                    color: appliedDates.date_from && dateTo &&
                      Math.round((new Date(dateTo).getTime() - new Date(dateFrom).getTime()) / 86400000) === preset.days
                      ? "var(--accent)" : "var(--text-tertiary)",
                    border: "1px solid var(--border-subtle)",
                    cursor: "pointer",
                  }}
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        {renderContent()}
      </main>
    </div>
  );
}
