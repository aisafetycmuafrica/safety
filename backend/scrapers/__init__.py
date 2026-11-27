"""SafetyPulse scrapers package."""
from .arxiv_scraper import fetch_arxiv_papers, fetch_semantic_scholar_papers
from .news_scraper import fetch_rss_feeds, fetch_alignment_forum_posts
from .conference_scraper import get_all_conferences
from .jobs_scraper import get_all_jobs
from .greenhouse_scraper import fetch_all_greenhouse_jobs
from .lever_scraper import fetch_all_lever_jobs
from .tavily_scraper import search_news as tavily_search_news
from .tavily_scraper import search_policy as tavily_search_policy
from .tavily_scraper import search_conferences as tavily_search_conferences

__all__ = [
    "fetch_arxiv_papers",
    "fetch_semantic_scholar_papers",
    "fetch_rss_feeds",
    "fetch_alignment_forum_posts",
    "get_all_conferences",
    "get_all_jobs",
    "fetch_all_greenhouse_jobs",
    "fetch_all_lever_jobs",
    "tavily_search_news",
    "tavily_search_policy",
    "tavily_search_conferences",
]
