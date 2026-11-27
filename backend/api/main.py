"""
SafetyPulse API — FastAPI backend.

Serves aggregated AI safety data and manages the scraping pipeline.
"""
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, date as date_type
from typing import Optional
import asyncio
import logging
import uuid
import os
import httpx

from models.database import init_db, SessionLocal, Paper, Conference, NewsItem, Job, PolicyUpdate, Organization, ScrapeLog
from scrapers import (
    fetch_arxiv_papers, fetch_semantic_scholar_papers,
    fetch_rss_feeds, get_all_conferences, get_all_jobs,
    tavily_search_news, tavily_search_policy,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()

WEBHOOK_URL = os.getenv("SCRAPE_WEBHOOK_URL")  # Optional Discord/Slack webhook


async def _retry_async(fn, retries=2, delay=5, source_name="unknown"):
    """Retry an async function with exponential backoff."""
    last_err = None
    for attempt in range(retries + 1):
        try:
            return await fn()
        except Exception as e:
            last_err = e
            if attempt < retries:
                wait = delay * (2 ** attempt)
                logger.warning(f"[{source_name}] Attempt {attempt+1} failed: {e} — retrying in {wait}s")
                await asyncio.sleep(wait)
            else:
                logger.error(f"[{source_name}] All {retries+1} attempts failed: {e}")
    raise last_err


async def _scrape_source(name, fetch_fn, source_results, errors):
    """Run a single scrape source with retry, recording results."""
    try:
        items = await _retry_async(fetch_fn, retries=2, delay=5, source_name=name)
        source_results[name] = {"items_found": len(items), "items_new": 0, "error": None}
        return items
    except Exception as e:
        err_msg = f"[{name}] {str(e)[:200]}"
        errors.append(err_msg)
        source_results[name] = {"items_found": 0, "items_new": 0, "error": err_msg}
        logger.error(err_msg)
        return []


async def send_webhook_notification(log: dict):
    """Send a summary to Discord/Slack webhook (if configured)."""
    if not WEBHOOK_URL:
        return
    status_emoji = "✅" if log["status"] == "completed" else "⚠️" if log["status"] == "partial" else "❌"
    lines = [
        f"{status_emoji} **SafetyPulse Daily Scrape** — {log['status'].upper()}",
        f"⏱ Duration: {log['duration_seconds']}s",
        f"📊 Found {log['total_items_found']} items, {log['total_items_new']} new",
        "",
    ]
    for src, res in log.get("source_results", {}).items():
        marker = "✓" if not res.get("error") else "✗"
        lines.append(f"  {marker} {src}: {res['items_found']} found, {res['items_new']} new")
    if log.get("errors"):
        lines.append(f"\n🚨 Errors ({len(log['errors'])}):")
        for e in log["errors"][:5]:
            lines.append(f"  • {e[:120]}")

    payload = {"content": "\n".join(lines)}  # Discord format
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(WEBHOOK_URL, json=payload)
    except Exception as e:
        logger.warning(f"Webhook notification failed: {e}")


async def run_scraping_pipeline():
    """Run the full scraping pipeline with per-source tracking and retry."""
    run_id = str(uuid.uuid4())
    started_at = datetime.utcnow()
    source_results = {}
    errors = []

    logger.info(f"Starting scraping pipeline (run_id={run_id[:8]})")

    db = SessionLocal()
    # Create the log entry immediately
    scrape_log = ScrapeLog(run_id=run_id, started_at=started_at, status="running")
    db.add(scrape_log)
    db.commit()

    try:
        # ─── 1. Papers (arXiv + Semantic Scholar) ───
        arxiv_papers = await _scrape_source(
            "arxiv", lambda: fetch_arxiv_papers(max_results=100, days_back=7),
            source_results, errors,
        )
        ss_papers = await _scrape_source(
            "semantic_scholar", lambda: fetch_semantic_scholar_papers(limit=50),
            source_results, errors,
        )
        all_papers = arxiv_papers + ss_papers
        new_papers = 0
        for p in all_papers:
            existing = db.query(Paper).filter(
                (Paper.arxiv_id == p.get("arxiv_id")) | (Paper.link == p["link"])
            ).first()
            if not existing:
                new_papers += 1
                db.add(Paper(
                    arxiv_id=p.get("arxiv_id"),
                    title=p["title"],
                    authors=p["authors"],
                    abstract=p.get("abstract"),
                    date_published=datetime.fromisoformat(p["date_published"]),
                    source=p["source"],
                    venue=p.get("venue", "Preprint"),
                    status=p.get("status", "new"),
                    tags=p.get("tags", []),
                    link=p["link"],
                    pdf_link=p.get("pdf_link"),
                    citation_count=p.get("citation_count", 0),
                ))
        if "arxiv" in source_results:
            source_results["arxiv"]["items_new"] = new_papers  # approximate split
        if "semantic_scholar" in source_results:
            source_results["semantic_scholar"]["items_new"] = 0

        # ─── 2. News (RSS + Tavily) ───
        rss_news = await _scrape_source(
            "rss_feeds", lambda: fetch_rss_feeds(days_back=14),
            source_results, errors,
        )
        tavily_news = await _scrape_source(
            "tavily_news", lambda: tavily_search_news(days_back=7),
            source_results, errors,
        )
        all_news = rss_news + tavily_news
        new_news = 0
        for n in all_news:
            existing = db.query(NewsItem).filter(NewsItem.link == n["link"]).first()
            if not existing:
                new_news += 1
                db.add(NewsItem(
                    title=n["title"],
                    source=n["source"],
                    date_published=datetime.fromisoformat(n["date_published"]),
                    category=n["category"],
                    summary=n.get("summary"),
                    link=n["link"],
                ))
        source_results.get("rss_feeds", {})["items_new"] = new_news
        source_results.get("tavily_news", {})["items_new"] = 0

        # ─── 3. Conferences ───
        conferences = await _scrape_source(
            "conferences", lambda: get_all_conferences(),
            source_results, errors,
        )
        new_confs = 0
        for c in conferences:
            existing = db.query(Conference).filter(Conference.name == c["name"]).first()
            if existing:
                if c.get("deadline"):
                    existing.deadline = datetime.fromisoformat(c["deadline"])
                if c.get("location"):
                    existing.location = c["location"]
            else:
                new_confs += 1
                db.add(Conference(
                    name=c["name"],
                    deadline=datetime.fromisoformat(c["deadline"]) if c.get("deadline") else None,
                    location=c.get("location"),
                    topics=c.get("topics", []),
                    conf_type=c.get("type", "conference"),
                    link=c.get("link"),
                    status=c.get("status", "open"),
                ))
        source_results.get("conferences", {})["items_new"] = new_confs

        # ─── 4. Jobs (Greenhouse + Lever + scrapers) ───
        jobs = await _scrape_source(
            "jobs", lambda: get_all_jobs(),
            source_results, errors,
        )
        new_jobs = 0
        for j in jobs:
            existing = db.query(Job).filter(Job.link == j["link"]).first()
            if not existing:
                new_jobs += 1
                db.add(Job(
                    title=j["title"],
                    organization=j["organization"],
                    location=j.get("location"),
                    job_type=j.get("job_type", "research"),
                    deadline=j.get("deadline", "Rolling"),
                    link=j["link"],
                    description=j.get("description"),
                ))
        source_results.get("jobs", {})["items_new"] = new_jobs

        # ─── 5. Policy (Tavily) ───
        policy_items = await _scrape_source(
            "tavily_policy", lambda: tavily_search_policy(days_back=14),
            source_results, errors,
        )
        new_policy = 0
        for p in policy_items:
            existing = db.query(PolicyUpdate).filter(PolicyUpdate.link == p["link"]).first()
            if not existing:
                new_policy += 1
                db.add(PolicyUpdate(
                    title=p["title"],
                    jurisdiction=p.get("jurisdiction", "International"),
                    region=p.get("region", "international"),
                    date_published=datetime.fromisoformat(p["date_published"]),
                    summary=p.get("summary"),
                    link=p["link"],
                    status=p.get("status", "active"),
                ))
        source_results.get("tavily_policy", {})["items_new"] = new_policy

        db.commit()

        # ─── Finalize log ───
        finished_at = datetime.utcnow()
        total_found = sum(r.get("items_found", 0) for r in source_results.values())
        total_new = new_papers + new_news + new_confs + new_jobs + new_policy
        final_status = "completed" if not errors else "partial"

        scrape_log.finished_at = finished_at
        scrape_log.status = final_status
        scrape_log.duration_seconds = int((finished_at - started_at).total_seconds())
        scrape_log.source_results = source_results
        scrape_log.total_items_found = total_found
        scrape_log.total_items_new = total_new
        scrape_log.errors = errors
        db.commit()

        logger.info(
            f"Scraping pipeline {final_status} (run_id={run_id[:8]}): "
            f"{total_found} found, {total_new} new, {len(errors)} errors, "
            f"{scrape_log.duration_seconds}s"
        )

        # Send webhook notification
        await send_webhook_notification({
            "status": final_status,
            "duration_seconds": scrape_log.duration_seconds,
            "total_items_found": total_found,
            "total_items_new": total_new,
            "source_results": source_results,
            "errors": errors,
        })

    except Exception as e:
        db.rollback()
        finished_at = datetime.utcnow()
        scrape_log.finished_at = finished_at
        scrape_log.status = "failed"
        scrape_log.duration_seconds = int((finished_at - started_at).total_seconds())
        scrape_log.source_results = source_results
        scrape_log.errors = errors + [f"Pipeline crash: {str(e)[:300]}"]
        db.commit()
        logger.error(f"Scraping pipeline failed (run_id={run_id[:8]}): {e}")

        await send_webhook_notification({
            "status": "failed",
            "duration_seconds": scrape_log.duration_seconds,
            "total_items_found": 0,
            "total_items_new": 0,
            "source_results": source_results,
            "errors": scrape_log.errors,
        })
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """App lifespan: init DB, seed data, and start scheduler."""
    init_db()
    logger.info("Database initialized")

    # Seed data on startup (idempotent — skips existing)
    from scripts.seed_organizations import seed as seed_orgs
    from scripts.seed_fellowships import seed as seed_fellowships
    seed_orgs()
    seed_fellowships()
    logger.info("Organization and fellowship seed complete")

    # Schedule daily scraping at 6 AM UTC
    scheduler.add_job(run_scraping_pipeline, "cron", hour=6, minute=0)
    scheduler.start()
    logger.info("Scheduler started — scraping daily at 06:00 UTC")

    # Run initial scrape on startup
    await run_scraping_pipeline()

    yield

    scheduler.shutdown()


app = FastAPI(
    title="SafetyPulse API",
    description="AI Safety aggregation platform API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── API ENDPOINTS ───

@app.get("/api/papers")
def get_papers(
    tag: str = Query(None, description="Filter by tag"),
    source: str = Query(None),
    date_from: Optional[date_type] = Query(None, description="Start date (YYYY-MM-DD)"),
    date_to: Optional[date_type] = Query(None, description="End date (YYYY-MM-DD)"),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
):
    """Get AI safety papers, optionally filtered by tag, source, or date range."""
    db = SessionLocal()
    try:
        query = db.query(Paper).filter(Paper.is_active == True)
        if source:
            query = query.filter(Paper.source == source)
        if date_from:
            query = query.filter(Paper.date_published >= datetime.combine(date_from, datetime.min.time()))
        if date_to:
            query = query.filter(Paper.date_published <= datetime.combine(date_to, datetime.max.time()))
        papers = query.order_by(Paper.date_published.desc()).offset(offset).limit(limit).all()

        results = []
        for p in papers:
            if tag and tag not in (p.tags or []):
                continue
            results.append({
                "id": p.id,
                "title": p.title,
                "authors": p.authors,
                "abstract": p.abstract,
                "date": p.date_published.isoformat(),
                "source": p.source,
                "venue": p.venue,
                "status": p.status,
                "tags": p.tags,
                "link": p.link,
                "pdf_link": p.pdf_link,
                "citations": p.citation_count,
            })
        return {"papers": results, "total": len(results)}
    finally:
        db.close()


@app.get("/api/conferences")
def get_conferences(
    conf_type: str = Query(None, description="conference or workshop"),
    status: str = Query(None),
    date_from: Optional[date_type] = Query(None, description="Deadline from (YYYY-MM-DD)"),
    date_to: Optional[date_type] = Query(None, description="Deadline to (YYYY-MM-DD)"),
):
    """Get upcoming conferences and deadlines."""
    db = SessionLocal()
    try:
        query = db.query(Conference)
        if conf_type:
            query = query.filter(Conference.conf_type == conf_type)
        if status:
            query = query.filter(Conference.status == status)
        if date_from:
            query = query.filter(Conference.deadline >= datetime.combine(date_from, datetime.min.time()))
        if date_to:
            query = query.filter(Conference.deadline <= datetime.combine(date_to, datetime.max.time()))
        confs = query.order_by(Conference.deadline.asc()).all()

        return {"conferences": [
            {
                "id": c.id,
                "name": c.name,
                "deadline": c.deadline.isoformat() if c.deadline else None,
                "event_date": c.event_date.isoformat() if c.event_date else None,
                "location": c.location,
                "topics": c.topics,
                "type": c.conf_type,
                "link": c.link,
                "status": c.status,
            }
            for c in confs
        ]}
    finally:
        db.close()


@app.get("/api/news")
def get_news(
    category: str = Query(None),
    source: str = Query(None),
    date_from: Optional[date_type] = Query(None, description="Start date (YYYY-MM-DD)"),
    date_to: Optional[date_type] = Query(None, description="End date (YYYY-MM-DD)"),
    limit: int = Query(50, le=200),
):
    """Get news and blog posts."""
    db = SessionLocal()
    try:
        query = db.query(NewsItem)
        if category:
            query = query.filter(NewsItem.category == category)
        if source:
            query = query.filter(NewsItem.source == source)
        if date_from:
            query = query.filter(NewsItem.date_published >= datetime.combine(date_from, datetime.min.time()))
        if date_to:
            query = query.filter(NewsItem.date_published <= datetime.combine(date_to, datetime.max.time()))
        items = query.order_by(NewsItem.date_published.desc()).limit(limit).all()

        return {"news": [
            {
                "id": n.id,
                "title": n.title,
                "source": n.source,
                "date": n.date_published.isoformat(),
                "category": n.category,
                "summary": n.summary,
                "link": n.link,
            }
            for n in items
        ]}
    finally:
        db.close()


@app.get("/api/jobs")
def get_jobs(
    job_type: str = Query(None),
    date_from: Optional[date_type] = Query(None, description="Posted from (YYYY-MM-DD)"),
    date_to: Optional[date_type] = Query(None, description="Posted to (YYYY-MM-DD)"),
    limit: int = Query(50, le=200),
):
    """Get job listings and fellowships."""
    db = SessionLocal()
    try:
        query = db.query(Job).filter(Job.is_active == True)
        if job_type:
            query = query.filter(Job.job_type == job_type)
        if date_from:
            query = query.filter(Job.date_scraped >= datetime.combine(date_from, datetime.min.time()))
        if date_to:
            query = query.filter(Job.date_scraped <= datetime.combine(date_to, datetime.max.time()))
        jobs = query.order_by(Job.date_scraped.desc()).limit(limit).all()

        return {"jobs": [
            {
                "id": j.id,
                "title": j.title,
                "organization": j.organization,
                "location": j.location,
                "type": j.job_type,
                "deadline": j.deadline,
                "link": j.link,
            }
            for j in jobs
        ]}
    finally:
        db.close()


@app.get("/api/fellowships")
def get_fellowships(
    date_from: Optional[date_type] = Query(None, description="Posted from (YYYY-MM-DD)"),
    date_to: Optional[date_type] = Query(None, description="Posted to (YYYY-MM-DD)"),
    limit: int = Query(50, le=200),
):
    """Get AI safety fellowships, internships, and grants."""
    db = SessionLocal()
    try:
        query = db.query(Job).filter(Job.is_active == True, Job.job_type == "fellowship")
        if date_from:
            query = query.filter(Job.date_scraped >= datetime.combine(date_from, datetime.min.time()))
        if date_to:
            query = query.filter(Job.date_scraped <= datetime.combine(date_to, datetime.max.time()))
        fellowships = query.order_by(Job.date_scraped.desc()).limit(limit).all()

        return {"fellowships": [
            {
                "id": f.id,
                "title": f.title,
                "organization": f.organization,
                "location": f.location,
                "type": f.job_type,
                "deadline": f.deadline,
                "description": f.description,
                "link": f.link,
            }
            for f in fellowships
        ]}
    finally:
        db.close()


@app.get("/api/policy")
def get_policy(
    region: str = Query(None),
    date_from: Optional[date_type] = Query(None, description="Start date (YYYY-MM-DD)"),
    date_to: Optional[date_type] = Query(None, description="End date (YYYY-MM-DD)"),
):
    """Get policy and governance updates."""
    db = SessionLocal()
    try:
        query = db.query(PolicyUpdate)
        if region:
            query = query.filter(PolicyUpdate.region == region)
        if date_from:
            query = query.filter(PolicyUpdate.date_published >= datetime.combine(date_from, datetime.min.time()))
        if date_to:
            query = query.filter(PolicyUpdate.date_published <= datetime.combine(date_to, datetime.max.time()))
        updates = query.order_by(PolicyUpdate.date_published.desc()).all()

        return {"policy": [
            {
                "id": p.id,
                "title": p.title,
                "jurisdiction": p.jurisdiction,
                "region": p.region,
                "date": p.date_published.isoformat(),
                "summary": p.summary,
                "link": p.link,
                "status": p.status,
            }
            for p in updates
        ]}
    finally:
        db.close()


@app.get("/api/organizations")
def get_organizations(org_type: str = Query(None)):
    """Get AI safety organization directory."""
    db = SessionLocal()
    try:
        query = db.query(Organization)
        if org_type:
            query = query.filter(Organization.org_type == org_type)
        orgs = query.order_by(Organization.name).all()

        return {"organizations": [
            {
                "id": o.id,
                "name": o.name,
                "type": o.org_type,
                "focus": o.focus,
                "location": o.location,
                "description": o.description,
                "link": o.link,
            }
            for o in orgs
        ]}
    finally:
        db.close()


@app.get("/api/stats")
def get_stats():
    """Get platform statistics."""
    from datetime import timedelta
    db = SessionLocal()
    try:
        one_week_ago = datetime.utcnow() - timedelta(days=7)
        return {
            "papers_total": db.query(Paper).count(),
            "papers_this_week": db.query(Paper).filter(
                Paper.date_published >= one_week_ago
            ).count(),
            "conferences_upcoming": db.query(Conference).count(),
            "jobs_active": db.query(Job).filter(Job.is_active == True, Job.job_type != "fellowship").count(),
            "fellowships_active": db.query(Job).filter(Job.is_active == True, Job.job_type == "fellowship").count(),
            "news_recent": db.query(NewsItem).count(),
            "policy_updates": db.query(PolicyUpdate).count(),
            "organizations": db.query(Organization).count(),
        }
    finally:
        db.close()


@app.post("/api/scrape")
async def trigger_scrape():
    """Manually trigger a scraping run (admin only)."""
    await run_scraping_pipeline()
    return {"status": "Scraping pipeline completed"}


@app.get("/api/scrape/status")
def get_scrape_status(limit: int = Query(5, le=20)):
    """Get recent scrape run history with per-source breakdown."""
    db = SessionLocal()
    try:
        logs = (
            db.query(ScrapeLog)
            .order_by(ScrapeLog.started_at.desc())
            .limit(limit)
            .all()
        )
        if not logs:
            return {"last_run": None, "history": [], "message": "No scrape runs recorded yet"}

        last = logs[0]
        return {
            "last_run": {
                "run_id": last.run_id,
                "status": last.status,
                "started_at": last.started_at.isoformat(),
                "finished_at": last.finished_at.isoformat() if last.finished_at else None,
                "duration_seconds": last.duration_seconds,
                "total_items_found": last.total_items_found,
                "total_items_new": last.total_items_new,
                "source_results": last.source_results,
                "errors": last.errors,
            },
            "history": [
                {
                    "run_id": log.run_id,
                    "status": log.status,
                    "started_at": log.started_at.isoformat(),
                    "duration_seconds": log.duration_seconds,
                    "total_items_found": log.total_items_found,
                    "total_items_new": log.total_items_new,
                    "error_count": len(log.errors or []),
                }
                for log in logs
            ],
        }
    finally:
        db.close()


@app.get("/api/health")
def health():
    """Health check endpoint."""
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}
