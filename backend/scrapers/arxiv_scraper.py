"""
arXiv scraper for AI safety papers.

Uses the arXiv API to fetch papers in relevant categories:
- cs.AI (Artificial Intelligence)
- cs.LG (Machine Learning)
- cs.CL (Computation and Language)

Filters for AI safety-related content using keyword matching.
"""
import httpx
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Optional
import asyncio
import logging
import os

logger = logging.getLogger(__name__)

ARXIV_API = "https://export.arxiv.org/api/query"

# Keywords for filtering AI safety papers
SAFETY_KEYWORDS = [
    "ai safety", "alignment", "aligned", "misalignment",
    "interpretability", "mechanistic interpretability", "explainability",
    "constitutional ai", "rlhf", "reinforcement learning from human feedback",
    "reward hacking", "reward model", "scalable oversight",
    "red teaming", "red-teaming", "adversarial robustness",
    "jailbreak", "prompt injection", "safety evaluation",
    "deceptive alignment", "deception", "sleeper agent",
    "ai governance", "ai regulation", "ai policy",
    "existential risk", "catastrophic risk", "x-risk",
    "value alignment", "corrigibility", "corrigible",
    "ai ethics", "fairness", "bias",
    "superalignment", "weak-to-strong",
    "feature steering", "representation engineering",
    "circuit analysis", "sparse autoencoder",
    "dangerous capabilities", "capability evaluation",
    "ai control", "control problem",
]

SAFETY_TAGS = {
    "alignment": [
        "alignment", "aligned", "misalignment", "value alignment",
        "rlhf", "constitutional ai", "corrigibility", "superalignment",
        "weak-to-strong", "scalable oversight", "reward",
        "deceptive alignment", "sleeper agent",
    ],
    "interpretability": [
        "interpretability", "mechanistic interpretability", "explainability",
        "feature steering", "representation engineering", "circuit analysis",
        "sparse autoencoder", "probing",
    ],
    "robustness": [
        "robustness", "adversarial", "red teaming", "red-teaming",
        "jailbreak", "prompt injection", "dangerous capabilities",
        "safety evaluation",
    ],
    "governance": [
        "governance", "regulation", "policy", "ethics",
        "existential risk", "catastrophic risk", "x-risk",
        "fairness", "bias", "ai control",
    ],
}


def classify_tags(title: str, abstract: str) -> list[str]:
    """Classify paper into safety-related tags based on title and abstract."""
    text = (title + " " + abstract).lower()
    tags = []
    for tag, keywords in SAFETY_TAGS.items():
        if any(kw in text for kw in keywords):
            tags.append(tag)
    return tags if tags else ["general"]


def is_safety_related(title: str, abstract: str) -> bool:
    """Check if a paper is related to AI safety."""
    text = (title + " " + abstract).lower()
    return any(kw in text for kw in SAFETY_KEYWORDS)


async def fetch_arxiv_papers(
    max_results: int = 100,
    days_back: int = 7,
    categories: Optional[list[str]] = None,
) -> list[dict]:
    """
    Fetch recent AI safety papers from arXiv.

    Args:
        max_results: Maximum number of results to fetch.
        days_back: How many days back to search.
        categories: arXiv categories to search (default: cs.AI, cs.LG, cs.CL).

    Returns:
        List of paper dicts with title, authors, abstract, date, link, tags.
    """
    if categories is None:
        categories = ["cs.AI", "cs.LG", "cs.CL"]

    # Build query: search in AI safety-related categories
    cat_query = " OR ".join(f"cat:{cat}" for cat in categories)

    # Also add keyword-based search for safety terms
    safety_terms = [
        "ai safety", "alignment", "interpretability",
        "robustness", "ai governance", "rlhf",
    ]
    keyword_query = " OR ".join(f'all:"{term}"' for term in safety_terms)

    query = f"({keyword_query}) AND ({cat_query})"

    params = {
        "search_query": query,
        "start": 0,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }

    papers = []
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
        try:
            response = await client.get(ARXIV_API, params=params)
            response.raise_for_status()
        except httpx.HTTPError as e:
            logger.error(f"arXiv API request failed: {e}")
            return []

    try:
        root = ET.fromstring(response.text)
    except ET.ParseError as e:
        logger.error(f"arXiv XML parse error: {e}")
        return []
    ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}

    cutoff = datetime.utcnow() - timedelta(days=days_back)

    for entry in root.findall("atom:entry", ns):
        title = entry.find("atom:title", ns).text.strip().replace("\n", " ")
        abstract = entry.find("atom:summary", ns).text.strip().replace("\n", " ")
        published = entry.find("atom:published", ns).text
        pub_date = datetime.fromisoformat(published.replace("Z", "+00:00"))

        if pub_date.replace(tzinfo=None) < cutoff:
            continue

        if not is_safety_related(title, abstract):
            continue

        # Extract authors
        authors = []
        for author in entry.findall("atom:author", ns):
            name = author.find("atom:name", ns).text
            authors.append(name)

        # Get arxiv ID from the entry id URL
        entry_id = entry.find("atom:id", ns).text
        arxiv_id = entry_id.split("/abs/")[-1]

        # Get PDF link
        pdf_link = None
        for link in entry.findall("atom:link", ns):
            if link.get("title") == "pdf":
                pdf_link = link.get("href")

        # Classify tags
        tags = classify_tags(title, abstract)

        papers.append({
            "arxiv_id": arxiv_id,
            "title": title,
            "authors": ", ".join(authors[:5]) + (" et al." if len(authors) > 5 else ""),
            "abstract": abstract[:500],
            "date_published": pub_date.isoformat(),
            "source": "arXiv",
            "venue": "Preprint",
            "status": "new",
            "tags": tags,
            "link": f"https://arxiv.org/abs/{arxiv_id}",
            "pdf_link": pdf_link,
        })

    logger.info(f"Fetched {len(papers)} AI safety papers from arXiv")
    return papers


async def fetch_semantic_scholar_papers(
    query: str = "AI safety alignment",
    limit: int = 50,
) -> list[dict]:
    """
    Fetch papers from Semantic Scholar API.

    Args:
        query: Search query string.
        limit: Maximum results.

    Returns:
        List of paper dicts.
    """
    url = "https://api.semanticscholar.org/graph/v1/paper/search"
    params = {
        "query": query,
        "limit": limit,
        "fields": "title,authors,abstract,year,venue,citationCount,url,externalIds",
        "sort": "citationCount:desc",
    }

    # Use API key if available (higher rate limits)
    headers = {}
    ss_key = os.getenv("SEMANTIC_SCHOLAR_API_KEY", "").strip()
    if ss_key:
        headers["x-api-key"] = ss_key
    else:
        logger.info("No Semantic Scholar API key set — using public rate limits (100 req/5min)")

    papers = []
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(url, params=params, headers=headers)
            if response.status_code == 429:
                logger.warning("Semantic Scholar rate limited — skipping this run")
                return []
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, Exception) as e:
            logger.error(f"Semantic Scholar API request failed: {e}")
            return []

    for paper in data.get("data", []):
        if not paper.get("title"):
            continue

        title = paper["title"]
        abstract = paper.get("abstract", "") or ""

        if not is_safety_related(title, abstract):
            continue

        authors = ", ".join(
            a.get("name", "Unknown") for a in (paper.get("authors") or [])[:5]
        )
        if len(paper.get("authors", [])) > 5:
            authors += " et al."

        arxiv_id = (paper.get("externalIds") or {}).get("ArXiv")
        tags = classify_tags(title, abstract)

        papers.append({
            "arxiv_id": arxiv_id,
            "title": title,
            "authors": authors,
            "abstract": abstract[:500] if abstract else None,
            "date_published": f"{paper.get('year', 2026)}-01-01T00:00:00",
            "source": "Semantic Scholar",
            "venue": paper.get("venue") or "Unknown",
            "status": "new",
            "tags": tags,
            "link": paper.get("url", "#"),
            "pdf_link": None,
            "citation_count": paper.get("citationCount", 0),
        })

    logger.info(f"Fetched {len(papers)} AI safety papers from Semantic Scholar")
    return papers


if __name__ == "__main__":
    # Quick test
    async def main():
        papers = await fetch_arxiv_papers(max_results=20, days_back=30)
        for p in papers[:5]:
            print(f"[{p['date_published'][:10]}] {p['title']}")
            print(f"  Tags: {p['tags']}")
            print()

    asyncio.run(main())
