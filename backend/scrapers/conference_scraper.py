"""
Conference deadline scraper for AI/ML safety conferences.

Scrapes conference deadlines from multiple sources:
- AI Conference Deadlines (aideadlin.es-style sites)
- Individual conference websites
- WikiCFP
"""
import httpx
from bs4 import BeautifulSoup
from datetime import datetime
from typing import Optional
import logging
import re

logger = logging.getLogger(__name__)

# Curated list of AI safety-relevant conferences
# Updated manually + scraped from deadline tracker sites
KNOWN_CONFERENCES = [
    {
        "name": "NeurIPS",
        "full_name": "Conference on Neural Information Processing Systems",
        "topics": ["ML", "AI Safety", "Deep Learning"],
        "type": "conference",
        "url": "https://neurips.cc/",
    },
    {
        "name": "ICML",
        "full_name": "International Conference on Machine Learning",
        "topics": ["ML", "AI Safety"],
        "type": "conference",
        "url": "https://icml.cc/",
    },
    {
        "name": "ICLR",
        "full_name": "International Conference on Learning Representations",
        "topics": ["ML", "Alignment", "Deep Learning"],
        "type": "conference",
        "url": "https://iclr.cc/",
    },
    {
        "name": "AAAI",
        "full_name": "AAAI Conference on Artificial Intelligence",
        "topics": ["AI", "Safety", "Ethics"],
        "type": "conference",
        "url": "https://aaai.org/conference/aaai/",
    },
    {
        "name": "ACM FAccT",
        "full_name": "ACM Conference on Fairness, Accountability, and Transparency",
        "topics": ["Fairness", "Accountability", "AI Ethics"],
        "type": "conference",
        "url": "https://facctconference.org/",
    },
    {
        "name": "AIES",
        "full_name": "AAAI/ACM Conference on AI, Ethics, and Society",
        "topics": ["Ethics", "Safety", "Governance"],
        "type": "conference",
        "url": "https://www.aies-conference.com/",
    },
    {
        "name": "SaTML",
        "full_name": "IEEE Conference on Secure and Trustworthy Machine Learning",
        "topics": ["Safety", "Security", "ML"],
        "type": "conference",
        "url": "https://satml.org/",
    },
    {
        "name": "COLM",
        "full_name": "Conference on Language Modeling",
        "topics": ["LLMs", "Safety", "Alignment"],
        "type": "conference",
        "url": "https://colmweb.org/",
    },
    {
        "name": "ACL",
        "full_name": "Annual Meeting of the Association for Computational Linguistics",
        "topics": ["NLP", "Safety", "LLMs"],
        "type": "conference",
        "url": "https://www.aclweb.org/portal/",
    },
    {
        "name": "NAACL",
        "full_name": "North American Chapter of the ACL",
        "topics": ["NLP", "Safety", "LLMs"],
        "type": "conference",
        "url": "https://naacl.org/",
    },
    {
        "name": "EMNLP",
        "full_name": "Empirical Methods in Natural Language Processing",
        "topics": ["NLP", "Safety", "Alignment"],
        "type": "conference",
        "url": "https://www.aclweb.org/portal/emnlp",
    },
    {
        "name": "CVPR",
        "full_name": "IEEE/CVF Conference on Computer Vision and Pattern Recognition",
        "topics": ["CV", "Robustness", "Safety"],
        "type": "conference",
        "url": "https://cvpr.thecvf.com/",
    },
    {
        "name": "IJCAI",
        "full_name": "International Joint Conference on Artificial Intelligence",
        "topics": ["AI", "Safety", "Ethics"],
        "type": "conference",
        "url": "https://www.ijcai.org/",
    },
    # Safety-specific workshops and events
    {
        "name": "AI Safety Camp",
        "full_name": "AI Safety Camp",
        "topics": ["Alignment", "Safety", "Research"],
        "type": "workshop",
        "url": "https://aisafety.camp/",
    },
    {
        "name": "MATS",
        "full_name": "ML Alignment Theory Scholars",
        "topics": ["Alignment", "Interpretability", "Safety"],
        "type": "workshop",
        "url": "https://www.matsprogram.org/",
    },
    {
        "name": "SafeAI Workshop",
        "full_name": "Workshop on Artificial Intelligence Safety (SafeAI @ AAAI)",
        "topics": ["Safety", "Robustness", "Governance"],
        "type": "workshop",
        "url": "https://safeai.webs.upv.es/",
    },
]


async def scrape_ai_deadlines() -> list[dict]:
    """
    Scrape conference deadlines from AI deadline tracker sites.

    Returns:
        List of conference dicts with name, deadline, event_date, location, etc.
    """
    conferences = []
    urls = [
        "https://aideadlin.es/?sub=ML,AI,NLP,CV,RO,SP",
        "https://deadlines.sshu.space/",
    ]

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        for url in urls:
            try:
                response = await client.get(url)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, "lxml")

                # Parse conference entries - structure varies by site
                # This is a generic parser that handles common formats
                for row in soup.select("tr, .conf-row, .deadline-item"):
                    name_el = row.select_one(".conf-name, .name, td:first-child")
                    deadline_el = row.select_one(".deadline, .date, td:nth-child(2)")

                    if not name_el or not deadline_el:
                        continue

                    name = name_el.get_text(strip=True)
                    deadline_text = deadline_el.get_text(strip=True)

                    # Try to parse deadline
                    try:
                        deadline = datetime.strptime(deadline_text, "%Y-%m-%d")
                    except (ValueError, TypeError):
                        continue

                    # Check if safety-relevant
                    safety_conf_names = [c["name"].lower() for c in KNOWN_CONFERENCES]
                    safety_keywords = ["safety", "alignment", "ethics", "fairness", "trust"]
                    is_relevant = (
                        name.lower() in safety_conf_names
                        or any(kw in name.lower() for kw in safety_keywords)
                    )
                    if not is_relevant:
                        continue

                    # Try to extract the conference's own URL from the tracker row
                    conf_link = None
                    link_el = row.select_one("a[href]")
                    if link_el:
                        href = link_el.get("href", "")
                        # Only use it if it's an external link (not an anchor or tracker-internal link)
                        if href.startswith("http") and url not in href:
                            conf_link = href

                    # Fall back to known conference URL if we have it
                    if not conf_link:
                        for known in KNOWN_CONFERENCES:
                            if known["name"].lower() == name.lower():
                                conf_link = known["url"]
                                break

                    # Last resort: use the tracker URL
                    if not conf_link:
                        conf_link = url

                    conferences.append({
                        "name": name,
                        "deadline": deadline.isoformat(),
                        "event_date": None,
                        "location": None,
                        "topics": [],
                        "type": "conference",
                        "link": conf_link,
                        "status": "open" if deadline > datetime.utcnow() else "passed",
                    })

            except Exception as e:
                logger.warning(f"Failed to scrape {url}: {e}")
                continue

    logger.info(f"Scraped {len(conferences)} conference deadlines")
    return conferences


async def scrape_conference_page(url: str) -> Optional[dict]:
    """
    Scrape a specific conference page for deadline and event info.

    Args:
        url: Conference website URL.

    Returns:
        Dict with scraped conference details, or None on failure.
    """
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "lxml")
        except Exception as e:
            logger.warning(f"Failed to scrape conference page {url}: {e}")
            return None

    text = soup.get_text()

    # Extract dates using regex patterns
    date_patterns = [
        r"submission\s*deadline[:\s]*(\w+\s+\d{1,2},?\s*\d{4})",
        r"paper\s*deadline[:\s]*(\w+\s+\d{1,2},?\s*\d{4})",
        r"deadline[:\s]*(\w+\s+\d{1,2},?\s*\d{4})",
        r"(\w+\s+\d{1,2}[-–]\d{1,2},?\s*\d{4})",  # Date ranges
    ]

    deadline = None
    for pattern in date_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                date_str = match.group(1).replace(",", "").strip()
                for fmt in ["%B %d %Y", "%b %d %Y", "%B %d, %Y"]:
                    try:
                        deadline = datetime.strptime(date_str, fmt)
                        break
                    except ValueError:
                        continue
            except Exception:
                pass
            if deadline:
                break

    # Extract location
    location = None
    loc_patterns = [
        r"(?:held|location|venue|place)[:\s]+([^.]+)",
        r"in\s+([A-Z][a-z]+(?:,\s*[A-Z][a-z]+)*)",
    ]
    for pattern in loc_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            location = match.group(1).strip()[:200]
            break

    return {
        "deadline": deadline.isoformat() if deadline else None,
        "location": location,
    }


async def get_all_conferences() -> list[dict]:
    """
    Get all AI safety-relevant conferences with deadlines.

    Combines curated list with scraped data.
    """
    conferences = []

    # Start with curated list and try to scrape current details
    for conf in KNOWN_CONFERENCES:
        details = await scrape_conference_page(conf["url"])
        conferences.append({
            "name": conf["name"],
            "deadline": details["deadline"] if details and details["deadline"] else None,
            "event_date": None,
            "location": details["location"] if details else None,
            "topics": conf["topics"],
            "type": conf["type"],
            "link": conf["url"],
            "status": "open",
        })

    # Also scrape deadline tracker sites
    scraped = await scrape_ai_deadlines()
    # Merge, avoiding duplicates
    known_names = {c["name"].lower() for c in conferences}
    for conf in scraped:
        if conf["name"].lower() not in known_names:
            conferences.append(conf)

    return conferences


if __name__ == "__main__":
    import asyncio

    async def main():
        confs = await get_all_conferences()
        for c in confs:
            print(f"{c['name']}: deadline={c['deadline']}, location={c['location']}")

    asyncio.run(main())
