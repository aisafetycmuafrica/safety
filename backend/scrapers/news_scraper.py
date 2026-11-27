"""
News and blog scraper for AI safety organizations.

Scrapes RSS feeds and blog pages from major AI safety organizations
to aggregate news and research updates.
"""
import httpx
import feedparser
from datetime import datetime, timedelta
from typing import Optional
import logging
import re

logger = logging.getLogger(__name__)

# RSS feeds from AI safety organizations and news sources
RSS_FEEDS = {
    "Anthropic Blog": "https://www.anthropic.com/feed.xml",
    "DeepMind Blog": "https://deepmind.google/blog/rss.xml",
    "OpenAI Blog": "https://openai.com/blog/rss.xml",
    "Alignment Forum": "https://www.alignmentforum.org/feed.xml?view=curated-rss",
    "LessWrong": "https://www.lesswrong.com/feed.xml?view=curated-rss",
    "AI Safety Camp": "https://aisafety.camp/feed/",
    "80,000 Hours": "https://80000hours.org/feed/",
    "MIRI": "https://intelligence.org/feed/",
    "Center for AI Safety": "https://safe.ai/feed",
    "GovAI": "https://www.governance.ai/feed",
    "Future of Life Institute": "https://futureoflife.org/feed/",
}

# Keywords for classifying news category
CATEGORY_KEYWORDS = {
    "research": [
        "paper", "research", "study", "findings", "results",
        "interpretability", "alignment", "training", "model",
        "evaluation", "benchmark", "architecture",
    ],
    "industry": [
        "launch", "release", "deploy", "product", "company",
        "partnership", "investment", "regulation", "policy",
        "compliance", "standard", "enterprise", "government",
    ],
    "community": [
        "fellowship", "program", "cohort", "event", "workshop",
        "camp", "meetup", "community", "hiring", "job",
        "grant", "scholarship", "mentor",
    ],
}


def classify_category(title: str, summary: str) -> str:
    """Classify news item into a category."""
    text = (title + " " + summary).lower()
    scores = {}
    for cat, keywords in CATEGORY_KEYWORDS.items():
        scores[cat] = sum(1 for kw in keywords if kw in text)
    return max(scores, key=scores.get) if max(scores.values()) > 0 else "research"


def clean_html(text: str) -> str:
    """Remove HTML tags and clean up text."""
    clean = re.sub(r"<[^>]+>", "", text)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean[:500]


async def fetch_rss_feeds(
    days_back: int = 30,
    feeds: Optional[dict[str, str]] = None,
) -> list[dict]:
    """
    Fetch news items from RSS feeds.

    Args:
        days_back: How many days back to include.
        feeds: Dict of {source_name: rss_url}. Uses defaults if None.

    Returns:
        List of news item dicts.
    """
    if feeds is None:
        feeds = RSS_FEEDS

    cutoff = datetime.utcnow() - timedelta(days=days_back)
    all_items = []

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        for source, url in feeds.items():
            try:
                response = await client.get(url)
                response.raise_for_status()
                feed = feedparser.parse(response.text)
            except Exception as e:
                logger.warning(f"Failed to fetch RSS from {source}: {e}")
                continue

            for entry in feed.entries:
                # Parse date
                pub_date = None
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    pub_date = datetime(*entry.published_parsed[:6])
                elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                    pub_date = datetime(*entry.updated_parsed[:6])

                if pub_date and pub_date < cutoff:
                    continue

                title = entry.get("title", "Untitled")
                summary = clean_html(entry.get("summary", entry.get("description", "")))
                link = entry.get("link", "#")
                category = classify_category(title, summary)

                # Check if it's AI safety related
                safety_terms = [
                    "safety", "alignment", "interpretability", "robustness",
                    "governance", "risk", "ethics", "red team", "evaluation",
                    "oversight", "control", "harmful", "bias", "fairness",
                ]
                text = (title + " " + summary).lower()
                if not any(term in text for term in safety_terms):
                    # Allow all posts from safety-focused orgs
                    safety_orgs = [
                        "Alignment Forum", "MIRI", "Center for AI Safety",
                        "AI Safety Camp", "GovAI",
                    ]
                    if source not in safety_orgs:
                        continue

                all_items.append({
                    "title": title,
                    "source": source,
                    "date_published": (pub_date or datetime.utcnow()).isoformat(),
                    "category": category,
                    "summary": summary,
                    "link": link,
                })

    # Sort by date descending
    all_items.sort(key=lambda x: x["date_published"], reverse=True)
    logger.info(f"Fetched {len(all_items)} news items from RSS feeds")
    return all_items


async def fetch_alignment_forum_posts(limit: int = 20) -> list[dict]:
    """
    Fetch curated posts from the Alignment Forum.

    Uses the GraphQL API to get recent high-karma posts.
    """
    url = "https://www.alignmentforum.org/graphql"
    query = """
    query {
      posts(input: {
        terms: {
          view: "curated"
          limit: %d
        }
      }) {
        results {
          title
          postedAt
          baseScore
          url
          user { displayName }
          htmlBody
        }
      }
    }
    """ % limit

    async with httpx.AsyncClient(timeout=20.0) as client:
        try:
            response = await client.post(url, json={"query": query})
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            logger.warning(f"Failed to fetch Alignment Forum: {e}")
            return []

    posts = []
    for post in data.get("data", {}).get("posts", {}).get("results", []):
        summary = clean_html(post.get("htmlBody", ""))
        posts.append({
            "title": post["title"],
            "source": "Alignment Forum",
            "date_published": post.get("postedAt", datetime.utcnow().isoformat()),
            "category": "research",
            "summary": summary,
            "link": f"https://www.alignmentforum.org{post.get('url', '')}",
        })

    return posts


if __name__ == "__main__":
    import asyncio

    async def main():
        items = await fetch_rss_feeds(days_back=14)
        for item in items[:10]:
            print(f"[{item['source']}] {item['title']}")
            print(f"  {item['date_published'][:10]} | {item['category']}")
            print()

    asyncio.run(main())
