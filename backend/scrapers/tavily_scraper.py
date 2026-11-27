"""
Tavily Search API integration for SafetyPulse.

Uses Tavily's AI-powered search to discover AI safety content that
RSS feeds and direct scraping might miss:
  - News and blog posts from sources we're not subscribed to
  - Policy and governance updates from government sites
  - Conference CFPs and workshop announcements
  - General AI safety developments

API docs: https://docs.tavily.com
Requires: TAVILY_API_KEY environment variable (free tier: 1,000 searches/month)
"""
import httpx
import os
import logging
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

TAVILY_API_URL = "https://api.tavily.com/search"

# Search queries organized by content type
SEARCH_QUERIES = {
    "news": [
        "AI safety news latest developments",
        "AI alignment research news this week",
        "artificial intelligence regulation news",
        "frontier AI safety announcements",
        "large language model safety update",
    ],
    "policy": [
        "AI regulation policy update government",
        "AI safety executive order legislation",
        "EU AI Act enforcement update",
        "AI governance framework new policy",
        "artificial intelligence safety standards regulation",
    ],
    "conferences": [
        "AI safety conference call for papers 2026 2027",
        "machine learning safety workshop deadline",
        "AI alignment conference submission deadline",
    ],
    "papers": [
        "AI safety research paper new preprint",
        "alignment interpretability new paper arxiv",
    ],
}

# Domains to prioritize in results
PRIORITY_DOMAINS = [
    "anthropic.com", "deepmind.google", "openai.com",
    "alignmentforum.org", "lesswrong.com",
    "governance.ai", "cais-ai.org", "futureoflife.org",
    "80000hours.org", "aisafety.camp",
    "arxiv.org", "transformer-circuits.pub",
    "whitehouse.gov", "congress.gov", "ec.europa.eu",
    "nist.gov", "bbc.com", "reuters.com", "techcrunch.com",
    "theverge.com", "wired.com", "arstechnica.com",
]

# Domains to exclude (aggregators, low-quality)
EXCLUDED_DOMAINS = [
    "reddit.com", "twitter.com", "x.com", "facebook.com",
    "pinterest.com", "quora.com", "medium.com",
]


def _get_api_key() -> Optional[str]:
    """Get Tavily API key from environment."""
    key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not key:
        logger.warning("TAVILY_API_KEY not set — Tavily search disabled")
        return None
    return key


async def tavily_search(
    query: str,
    api_key: str,
    search_depth: str = "advanced",
    max_results: int = 10,
    topic: str = "news",
    days: int = 7,
    include_domains: Optional[list[str]] = None,
    exclude_domains: Optional[list[str]] = None,
) -> list[dict]:
    """
    Perform a single Tavily search.

    Args:
        query: Search query string.
        api_key: Tavily API key.
        search_depth: "basic" or "advanced" (more thorough, uses more credits).
        max_results: Maximum number of results to return.
        topic: "general" or "news" (news returns more recent results).
        days: Number of days back to search (for news topic).
        include_domains: Only include results from these domains.
        exclude_domains: Exclude results from these domains.

    Returns:
        List of result dicts with title, url, content, published_date, score.
    """
    payload = {
        "api_key": api_key,
        "query": query,
        "search_depth": search_depth,
        "max_results": max_results,
        "topic": topic,
        "include_answer": False,
        "include_raw_content": False,
    }

    if days and topic == "news":
        payload["days"] = days

    if include_domains:
        payload["include_domains"] = include_domains
    if exclude_domains:
        payload["exclude_domains"] = exclude_domains

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(TAVILY_API_URL, json=payload)
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as e:
            logger.warning(f"Tavily API error: {e.response.status_code}")
            return []
        except Exception as e:
            logger.warning(f"Tavily search failed for '{query}': {e}")
            return []

    results = []
    for r in data.get("results", []):
        results.append({
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "content": r.get("content", ""),
            "published_date": r.get("published_date"),
            "score": r.get("score", 0),
        })

    return results


async def search_news(days_back: int = 7) -> list[dict]:
    """
    Search for AI safety news and blog posts.

    Returns:
        List of news item dicts ready for the database.
    """
    api_key = _get_api_key()
    if not api_key:
        return []

    all_results = []
    seen_urls = set()

    for query in SEARCH_QUERIES["news"]:
        results = await tavily_search(
            query=query,
            api_key=api_key,
            topic="news",
            days=days_back,
            max_results=8,
            exclude_domains=EXCLUDED_DOMAINS,
        )
        for r in results:
            if r["url"] not in seen_urls and r["score"] > 0.5:
                seen_urls.add(r["url"])
                all_results.append({
                    "title": r["title"],
                    "source": _extract_source(r["url"]),
                    "date_published": _parse_date(r["published_date"]),
                    "category": _classify_news_category(r["title"], r["content"]),
                    "summary": r["content"][:500] if r["content"] else "",
                    "link": r["url"],
                    "tavily_score": r["score"],
                })

    logger.info(f"Tavily news search returned {len(all_results)} items")
    return all_results


async def search_policy(days_back: int = 14) -> list[dict]:
    """
    Search for AI policy and governance updates.

    Returns:
        List of policy update dicts ready for the database.
    """
    api_key = _get_api_key()
    if not api_key:
        return []

    all_results = []
    seen_urls = set()

    for query in SEARCH_QUERIES["policy"]:
        results = await tavily_search(
            query=query,
            api_key=api_key,
            topic="news",
            days=days_back,
            max_results=5,
            exclude_domains=EXCLUDED_DOMAINS,
        )
        for r in results:
            if r["url"] not in seen_urls and r["score"] > 0.5:
                seen_urls.add(r["url"])
                all_results.append({
                    "title": r["title"],
                    "jurisdiction": _detect_jurisdiction(r["title"], r["content"]),
                    "region": _detect_region(r["title"], r["content"]),
                    "date_published": _parse_date(r["published_date"]),
                    "summary": r["content"][:500] if r["content"] else "",
                    "link": r["url"],
                    "status": "active",
                    "tavily_score": r["score"],
                })

    logger.info(f"Tavily policy search returned {len(all_results)} items")
    return all_results


async def search_conferences(days_back: int = 30) -> list[dict]:
    """
    Search for AI safety conference CFPs and workshop announcements.

    Returns:
        List of conference/workshop dicts.
    """
    api_key = _get_api_key()
    if not api_key:
        return []

    all_results = []
    seen_urls = set()

    for query in SEARCH_QUERIES["conferences"]:
        results = await tavily_search(
            query=query,
            api_key=api_key,
            topic="general",
            max_results=5,
            search_depth="advanced",
            exclude_domains=EXCLUDED_DOMAINS,
        )
        for r in results:
            if r["url"] not in seen_urls and r["score"] > 0.6:
                seen_urls.add(r["url"])
                all_results.append({
                    "title": r["title"],
                    "url": r["url"],
                    "content": r["content"],
                    "score": r["score"],
                })

    logger.info(f"Tavily conference search returned {len(all_results)} items")
    return all_results


# ─── Helper Functions ───

def _extract_source(url: str) -> str:
    """Extract a human-readable source name from a URL."""
    from urllib.parse import urlparse
    domain = urlparse(url).netloc.lower()
    domain = domain.replace("www.", "")

    source_map = {
        "anthropic.com": "Anthropic Blog",
        "deepmind.google": "Google DeepMind",
        "openai.com": "OpenAI",
        "alignmentforum.org": "Alignment Forum",
        "lesswrong.com": "LessWrong",
        "governance.ai": "GovAI",
        "cais-ai.org": "CAIS",
        "futureoflife.org": "Future of Life Institute",
        "80000hours.org": "80,000 Hours",
        "arxiv.org": "arXiv",
        "whitehouse.gov": "White House",
        "nist.gov": "NIST",
        "bbc.com": "BBC",
        "reuters.com": "Reuters",
        "techcrunch.com": "TechCrunch",
        "theverge.com": "The Verge",
        "wired.com": "Wired",
        "arstechnica.com": "Ars Technica",
    }

    return source_map.get(domain, domain.split(".")[0].title())


def _parse_date(date_str: Optional[str]) -> str:
    """Parse a date string into ISO format, defaulting to today."""
    if not date_str:
        return datetime.utcnow().isoformat()

    # Tavily returns dates in various formats
    for fmt in ["%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%B %d, %Y", "%b %d, %Y"]:
        try:
            return datetime.strptime(date_str[:19], fmt).isoformat()
        except (ValueError, TypeError):
            continue

    return datetime.utcnow().isoformat()


def _classify_news_category(title: str, content: str) -> str:
    """Classify news into research, industry, community, or policy."""
    text = f"{title} {content}".lower()

    if any(w in text for w in ["paper", "arxiv", "study", "findings", "research"]):
        return "research"
    if any(w in text for w in ["policy", "regulation", "government", "legislation", "act"]):
        return "policy"
    if any(w in text for w in ["company", "launch", "product", "announce", "release", "funding"]):
        return "industry"
    return "community"


def _detect_jurisdiction(title: str, content: str) -> str:
    """Detect the jurisdiction of a policy update."""
    text = f"{title} {content}".lower()

    jurisdictions = {
        "United States": ["united states", "u.s.", "us ", "federal", "congress", "white house", "biden", "senate"],
        "European Union": ["eu ", "european", "brussels", "ai act", "european commission"],
        "United Kingdom": ["uk ", "britain", "british", "london", "parliament"],
        "China": ["china", "chinese", "beijing"],
        "International": ["united nations", "g7", "g20", "oecd", "global", "international"],
    }

    for jurisdiction, keywords in jurisdictions.items():
        if any(kw in text for kw in keywords):
            return jurisdiction

    return "International"


def _detect_region(title: str, content: str) -> str:
    """Detect the region of a policy update."""
    jurisdiction = _detect_jurisdiction(title, content)
    region_map = {
        "United States": "north_america",
        "European Union": "europe",
        "United Kingdom": "europe",
        "China": "asia",
        "International": "international",
    }
    return region_map.get(jurisdiction, "international")


if __name__ == "__main__":
    import asyncio

    async def main():
        print("=== News ===")
        news = await search_news(days_back=7)
        for n in news[:5]:
            print(f"  [{n['source']}] {n['title']}")
            print(f"    {n['link']}")

        print("\n=== Policy ===")
        policy = await search_policy(days_back=14)
        for p in policy[:5]:
            print(f"  [{p['jurisdiction']}] {p['title']}")
            print(f"    {p['link']}")

    asyncio.run(main())
