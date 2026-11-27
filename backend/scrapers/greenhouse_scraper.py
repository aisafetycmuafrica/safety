"""
Greenhouse Job Board API scraper.

Fetches job listings from AI safety organizations that use Greenhouse ATS.
Uses the public Job Board API — no authentication required.

API docs: https://developers.greenhouse.io/job-board
Endpoint: GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true
"""
import httpx
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# AI safety orgs on Greenhouse with their board tokens
# Board token is the subdomain in boards.greenhouse.io/{token}
GREENHOUSE_BOARDS = {
    "anthropic": {
        "org": "Anthropic",
        "token": "anthropic",
        "safety_teams": ["alignment", "safety", "interpretability", "policy", "research"],
    },
    "openai": {
        "org": "OpenAI",
        "token": "openai",
        "safety_teams": ["safety", "alignment", "research", "policy", "preparedness"],
    },
    "deepmind": {
        "org": "Google DeepMind",
        "token": "deepmind",
        "safety_teams": ["safety", "alignment", "ethics", "research", "responsible"],
    },
    "cohere": {
        "org": "Cohere",
        "token": "cohere",
        "safety_teams": ["safety", "responsible", "research"],
    },
    "meta": {
        "org": "Meta AI (FAIR)",
        "token": "meta",
        "safety_teams": ["responsible", "safety", "ai research"],
    },
}

BASE_URL = "https://boards-api.greenhouse.io/v1/boards"

# Keywords that indicate a safety-related role
SAFETY_KEYWORDS = [
    "safety", "alignment", "interpretability", "responsible",
    "trust", "ethics", "policy", "governance", "red team",
    "security", "assurance", "fairness", "robustness",
    "preparedness", "frontier risk", "societal impact",
]


def is_safety_role(title: str, department: str = "") -> bool:
    """Check if a job title or department suggests an AI safety role."""
    text = f"{title} {department}".lower()
    return any(kw in text for kw in SAFETY_KEYWORDS)


def classify_job_type(title: str) -> str:
    """Classify job type from title."""
    title_lower = title.lower()
    if any(w in title_lower for w in ["intern", "fellowship", "scholar", "fellow"]):
        return "fellowship"
    if any(w in title_lower for w in ["research", "scientist", "researcher"]):
        return "research"
    if any(w in title_lower for w in ["engineer", "developer", "swe", "infrastructure"]):
        return "engineering"
    if any(w in title_lower for w in ["policy", "governance", "government", "counsel"]):
        return "policy"
    if any(w in title_lower for w in ["manager", "lead", "director", "head"]):
        return "leadership"
    return "other"


async def fetch_greenhouse_jobs(
    board_token: str,
    org_name: str,
    safety_teams: list[str],
    safety_only: bool = True,
) -> list[dict]:
    """
    Fetch jobs from a single Greenhouse board.

    Args:
        board_token: The company's Greenhouse board identifier.
        org_name: Human-readable organization name.
        safety_teams: Team/department keywords to filter for safety roles.
        safety_only: If True, only return safety-related positions.

    Returns:
        List of job dicts with title, organization, location, link, etc.
    """
    url = f"{BASE_URL}/{board_token}/jobs"
    params = {"content": "true"}

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        try:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as e:
            logger.warning(f"Greenhouse API error for {board_token}: {e.response.status_code}")
            return []
        except Exception as e:
            logger.warning(f"Failed to fetch Greenhouse jobs for {board_token}: {e}")
            return []

    jobs = []
    for job in data.get("jobs", []):
        title = job.get("title", "")
        location = job.get("location", {}).get("name", "")

        # Extract department from departments array
        departments = job.get("departments", [])
        department = departments[0].get("name", "") if departments else ""

        # Filter for safety-related roles
        if safety_only:
            dept_match = any(
                team.lower() in department.lower() for team in safety_teams
            )
            title_match = is_safety_role(title, department)
            if not dept_match and not title_match:
                continue

        jobs.append({
            "title": title,
            "organization": org_name,
            "location": location,
            "job_type": classify_job_type(title),
            "department": department,
            "link": job.get("absolute_url", ""),
            "deadline": "Rolling",
            "description": _extract_text(job.get("content", "")),
            "source": "greenhouse",
            "external_id": str(job.get("id", "")),
            "updated_at": job.get("updated_at", ""),
        })

    logger.info(f"Fetched {len(jobs)} safety jobs from Greenhouse/{board_token}")
    return jobs


def _extract_text(html_content: str, max_length: int = 500) -> str:
    """Strip HTML tags and truncate description."""
    if not html_content:
        return ""
    import re
    text = re.sub(r"<[^>]+>", " ", html_content)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_length] + "..." if len(text) > max_length else text


async def fetch_all_greenhouse_jobs(safety_only: bool = True) -> list[dict]:
    """
    Fetch jobs from all configured Greenhouse boards.

    Args:
        safety_only: If True, only return safety-related positions.

    Returns:
        Combined list of jobs from all Greenhouse orgs.
    """
    all_jobs = []
    for board_id, config in GREENHOUSE_BOARDS.items():
        jobs = await fetch_greenhouse_jobs(
            board_token=config["token"],
            org_name=config["org"],
            safety_teams=config["safety_teams"],
            safety_only=safety_only,
        )
        all_jobs.extend(jobs)

    logger.info(f"Total Greenhouse jobs fetched: {len(all_jobs)}")
    return all_jobs


if __name__ == "__main__":
    import asyncio

    async def main():
        jobs = await fetch_all_greenhouse_jobs()
        for j in jobs:
            print(f"[{j['organization']}] {j['title']} — {j['location']} ({j['job_type']})")
            print(f"  {j['link']}")

    asyncio.run(main())
