"""
AI Safety job and fellowship aggregator.

Primary sources (structured APIs — reliable):
  - Greenhouse Job Board API (Anthropic, OpenAI, DeepMind, etc.)
  - Lever Postings API (Redwood Research, ARC, Conjecture, etc.)

Secondary sources (HTML scraping — fallback):
  - AI Safety Careers (aisafetycareers.com)
  - 80,000 Hours job board
  - Individual org career pages not on Greenhouse/Lever
"""
import httpx
from bs4 import BeautifulSoup
import logging

from scrapers.greenhouse_scraper import fetch_all_greenhouse_jobs
from scrapers.lever_scraper import fetch_all_lever_jobs

logger = logging.getLogger(__name__)

# Career pages for orgs NOT on Greenhouse or Lever
# (orgs already in greenhouse_scraper.py or lever_scraper.py are excluded)
FALLBACK_CAREER_PAGES = {
    "MIRI": "https://intelligence.org/careers/",
}

# Safety-related job title keywords
SAFETY_JOB_KEYWORDS = [
    "safety", "alignment", "interpretability", "red team",
    "trust", "responsible", "ethics", "fairness",
    "evaluation", "robustness", "security",
    "policy", "governance", "fellow",
]


def classify_job_type(title: str, description: str = "") -> str:
    """Classify job into type based on title and description."""
    text = (title + " " + description).lower()
    if any(kw in text for kw in ["fellow", "scholarship", "grant", "stipend", "intern"]):
        return "fellowship"
    if any(kw in text for kw in ["engineer", "developer", "infrastructure", "platform"]):
        return "engineering"
    if any(kw in text for kw in ["policy", "governance", "advocacy", "legal"]):
        return "policy"
    return "research"


async def scrape_aisafety_careers() -> list[dict]:
    """Scrape job listings from aisafetycareers.com."""
    url = "https://www.aisafetycareers.com/jobs"
    jobs = []

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "lxml")
        except Exception as e:
            logger.warning(f"Failed to scrape AI Safety Careers: {e}")
            return []

    for listing in soup.select(".job-listing, .job-card, article"):
        title_el = listing.select_one("h2, h3, .job-title")
        org_el = listing.select_one(".organization, .company, .job-org")
        location_el = listing.select_one(".location, .job-location")
        link_el = listing.select_one("a[href]")

        if not title_el:
            continue

        title = title_el.get_text(strip=True)
        org = org_el.get_text(strip=True) if org_el else "Unknown"
        location = location_el.get_text(strip=True) if location_el else "Remote"
        link = link_el.get("href", "#") if link_el else "#"

        if not link.startswith("http"):
            link = f"https://www.aisafetycareers.com{link}"

        jobs.append({
            "title": title,
            "organization": org,
            "location": location,
            "job_type": classify_job_type(title),
            "deadline": "Rolling",
            "link": link,
            "description": None,
            "source": "aisafetycareers",
        })

    logger.info(f"Scraped {len(jobs)} jobs from AI Safety Careers")
    return jobs


async def scrape_80k_hours_jobs() -> list[dict]:
    """Scrape AI safety job listings from 80,000 Hours job board."""
    url = "https://jobs.80000hours.org/jobs?areas=AI+safety+%26+policy"
    jobs = []

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "lxml")
        except Exception as e:
            logger.warning(f"Failed to scrape 80,000 Hours: {e}")
            return []

    for listing in soup.select(".job-listing, .card, article"):
        title_el = listing.select_one("h2, h3, .title")
        org_el = listing.select_one(".organization, .org")
        link_el = listing.select_one("a[href]")

        if not title_el:
            continue

        title = title_el.get_text(strip=True)
        org = org_el.get_text(strip=True) if org_el else "Unknown"
        link = link_el.get("href", "#") if link_el else "#"

        jobs.append({
            "title": title,
            "organization": org,
            "location": "Various",
            "job_type": classify_job_type(title),
            "deadline": "Rolling",
            "link": link,
            "description": None,
            "source": "80000hours",
        })

    logger.info(f"Scraped {len(jobs)} jobs from 80,000 Hours")
    return jobs


async def scrape_org_careers(org: str, url: str) -> list[dict]:
    """
    Scrape career page of a specific organization for safety roles.
    Used only for orgs not on Greenhouse or Lever.
    """
    jobs = []

    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "lxml")
        except Exception as e:
            logger.warning(f"Failed to scrape {org} careers: {e}")
            return []

    for el in soup.select("a[href]"):
        text = el.get_text(strip=True)
        if not text or len(text) < 5 or len(text) > 200:
            continue

        if any(kw in text.lower() for kw in SAFETY_JOB_KEYWORDS):
            href = el.get("href", "#")
            if not href.startswith("http"):
                href = url.rstrip("/") + "/" + href.lstrip("/")

            jobs.append({
                "title": text,
                "organization": org,
                "location": "See listing",
                "job_type": classify_job_type(text),
                "deadline": "Rolling",
                "link": href,
                "description": None,
                "source": "career_page",
            })

    # Deduplicate by title
    seen = set()
    unique_jobs = []
    for j in jobs:
        if j["title"] not in seen:
            seen.add(j["title"])
            unique_jobs.append(j)

    logger.info(f"Scraped {len(unique_jobs)} safety jobs from {org}")
    return unique_jobs


async def get_all_jobs() -> list[dict]:
    """
    Fetch all AI safety job listings from all sources.

    Priority order:
      1. Greenhouse API (structured, reliable)
      2. Lever API (structured, reliable)
      3. AI Safety Careers (HTML scraping)
      4. 80,000 Hours (HTML scraping)
      5. Fallback org career pages (HTML scraping)
    """
    all_jobs = []

    # ─── Primary: Structured APIs ───
    greenhouse_jobs = await fetch_all_greenhouse_jobs(safety_only=True)
    lever_jobs = await fetch_all_lever_jobs()
    all_jobs.extend(greenhouse_jobs)
    all_jobs.extend(lever_jobs)

    logger.info(
        f"API sources: {len(greenhouse_jobs)} Greenhouse + {len(lever_jobs)} Lever"
    )

    # ─── Secondary: HTML Scraping ───
    jobs_safety = await scrape_aisafety_careers()
    jobs_80k = await scrape_80k_hours_jobs()
    all_jobs.extend(jobs_safety)
    all_jobs.extend(jobs_80k)

    # Fallback org pages (only those not already covered by Greenhouse/Lever)
    for org, url in FALLBACK_CAREER_PAGES.items():
        org_jobs = await scrape_org_careers(org, url)
        all_jobs.extend(org_jobs)

    # ─── Deduplicate ───
    # Prefer API results over scraped ones (they come first)
    seen_links = set()
    seen_titles_orgs = set()
    unique = []
    for j in all_jobs:
        link_key = j["link"]
        title_org_key = f"{j['title'].lower()}|{j['organization'].lower()}"

        if link_key not in seen_links and title_org_key not in seen_titles_orgs:
            seen_links.add(link_key)
            seen_titles_orgs.add(title_org_key)
            unique.append(j)

    logger.info(f"Total unique jobs after dedup: {len(unique)}")
    return unique


if __name__ == "__main__":
    import asyncio

    async def main():
        jobs = await get_all_jobs()
        print(f"\n{'='*60}")
        print(f"Total: {len(jobs)} unique safety jobs")
        print(f"{'='*60}\n")

        by_source = {}
        for j in jobs:
            src = j.get("source", "unknown")
            by_source[src] = by_source.get(src, 0) + 1

        for src, count in sorted(by_source.items(), key=lambda x: -x[1]):
            print(f"  {src}: {count} jobs")

        print()
        for j in jobs[:15]:
            print(f"[{j['organization']}] {j['title']} ({j['job_type']})")
            print(f"  src={j.get('source', '?')}  {j['link']}")

    asyncio.run(main())
