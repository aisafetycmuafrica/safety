"""
Lever Postings API scraper.

Fetches job listings from AI safety organizations that use Lever ATS.
Uses the public Postings API — no authentication required.

API docs: https://github.com/lever/postings-api
Endpoint: GET https://api.lever.co/v0/postings/{company}?mode=json
"""
import httpx
import logging

logger = logging.getLogger(__name__)

# AI safety orgs on Lever with their site slugs
# Slug is the subdomain in jobs.lever.co/{slug}
LEVER_COMPANIES = {
    "redwoodresearch": {
        "org": "Redwood Research",
        "slug": "redwoodresearch",
        "safety_teams": ["research", "alignment", "interpretability"],
    },
    "alignmentresearchcenter": {
        "org": "ARC (Alignment Research Center)",
        "slug": "alignmentresearchcenter",
        # ARC is all safety — no filtering needed
        "safety_teams": [],
        "all_safety": True,
    },
    "ought": {
        "org": "Ought (Elicit)",
        "slug": "ought",
        "safety_teams": ["research", "alignment"],
        "all_safety": True,
    },
    "cais": {
        "org": "Center for AI Safety",
        "slug": "centerforaisafety",
        "safety_teams": [],
        "all_safety": True,
    },
    "conjecture": {
        "org": "Conjecture",
        "slug": "conjecture",
        "safety_teams": ["alignment", "research"],
        "all_safety": True,
    },
}

BASE_URL = "https://api.lever.co/v0/postings"
EU_BASE_URL = "https://api.eu.lever.co/v0/postings"

# Keywords that indicate a safety-related role
SAFETY_KEYWORDS = [
    "safety", "alignment", "interpretability", "responsible",
    "trust", "ethics", "policy", "governance", "red team",
    "security", "assurance", "fairness", "robustness",
    "research", "scientist",
]


def classify_job_type(title: str, commitment: str = "") -> str:
    """Classify job type from title and commitment."""
    text = f"{title} {commitment}".lower()
    if any(w in text for w in ["intern", "fellowship", "scholar", "fellow"]):
        return "fellowship"
    if any(w in text for w in ["research", "scientist", "researcher"]):
        return "research"
    if any(w in text for w in ["engineer", "developer", "swe", "infrastructure"]):
        return "engineering"
    if any(w in text for w in ["policy", "governance", "government"]):
        return "policy"
    if any(w in text for w in ["manager", "lead", "director", "head"]):
        return "leadership"
    return "other"


async def fetch_lever_jobs(
    slug: str,
    org_name: str,
    safety_teams: list[str],
    all_safety: bool = False,
    use_eu: bool = False,
) -> list[dict]:
    """
    Fetch jobs from a single Lever company.

    Args:
        slug: The company's Lever site identifier.
        org_name: Human-readable organization name.
        safety_teams: Team keywords to filter for safety roles.
        all_safety: If True, treat all jobs from this org as safety-relevant.
        use_eu: If True, use the EU API endpoint.

    Returns:
        List of job dicts.
    """
    base = EU_BASE_URL if use_eu else BASE_URL
    url = f"{base}/{slug}"
    params = {"mode": "json"}

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        try:
            response = await client.get(url, params=params)
            response.raise_for_status()
            postings = response.json()
        except httpx.HTTPStatusError as e:
            logger.warning(f"Lever API error for {slug}: {e.response.status_code}")
            return []
        except Exception as e:
            logger.warning(f"Failed to fetch Lever jobs for {slug}: {e}")
            return []

    if not isinstance(postings, list):
        logger.warning(f"Unexpected Lever response format for {slug}")
        return []

    jobs = []
    for posting in postings:
        title = posting.get("text", "")
        categories = posting.get("categories", {})
        team = categories.get("team", "")
        department = categories.get("department", "")
        location = categories.get("location", "")
        commitment = categories.get("commitment", "")

        # Filter for safety-related roles
        if not all_safety:
            text = f"{title} {team} {department}".lower()
            team_match = any(t.lower() in text for t in safety_teams)
            keyword_match = any(kw in text for kw in SAFETY_KEYWORDS)
            if not team_match and not keyword_match:
                continue

        # Extract plain-text description
        description = posting.get("descriptionPlain", "")
        if len(description) > 500:
            description = description[:500] + "..."

        jobs.append({
            "title": title,
            "organization": org_name,
            "location": location,
            "job_type": classify_job_type(title, commitment),
            "department": team or department,
            "link": posting.get("hostedUrl", ""),
            "apply_link": posting.get("applyUrl", ""),
            "deadline": "Rolling",
            "description": description,
            "source": "lever",
            "external_id": posting.get("id", ""),
        })

    logger.info(f"Fetched {len(jobs)} safety jobs from Lever/{slug}")
    return jobs


async def fetch_all_lever_jobs() -> list[dict]:
    """
    Fetch jobs from all configured Lever companies.

    Returns:
        Combined list of jobs from all Lever orgs.
    """
    all_jobs = []
    for company_id, config in LEVER_COMPANIES.items():
        jobs = await fetch_lever_jobs(
            slug=config["slug"],
            org_name=config["org"],
            safety_teams=config["safety_teams"],
            all_safety=config.get("all_safety", False),
        )
        all_jobs.extend(jobs)

    logger.info(f"Total Lever jobs fetched: {len(all_jobs)}")
    return all_jobs


if __name__ == "__main__":
    import asyncio

    async def main():
        jobs = await fetch_all_lever_jobs()
        for j in jobs:
            print(f"[{j['organization']}] {j['title']} — {j['location']} ({j['job_type']})")
            print(f"  {j['link']}")

    asyncio.run(main())
