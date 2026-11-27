"""Database models for SafetyPulse."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, JSON, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()


class Paper(Base):
    __tablename__ = "papers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    arxiv_id = Column(String(50), unique=True, nullable=True)
    title = Column(String(500), nullable=False)
    authors = Column(Text, nullable=False)
    abstract = Column(Text, nullable=True)
    date_published = Column(DateTime, nullable=False)
    date_scraped = Column(DateTime, default=datetime.utcnow)
    source = Column(String(100), nullable=False)  # arXiv, Semantic Scholar, etc.
    venue = Column(String(200), nullable=True)     # NeurIPS, ICML, Preprint, etc.
    status = Column(String(50), default="new")     # new, accepted, featured
    tags = Column(JSON, default=list)              # alignment, robustness, etc.
    link = Column(String(500), nullable=False)
    pdf_link = Column(String(500), nullable=True)
    citation_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)


class Conference(Base):
    __tablename__ = "conferences"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(300), nullable=False)
    deadline = Column(DateTime, nullable=True)
    event_date = Column(DateTime, nullable=True)
    location = Column(String(300), nullable=True)
    topics = Column(JSON, default=list)
    conf_type = Column(String(50), default="conference")  # conference, workshop
    link = Column(String(500), nullable=True)
    status = Column(String(50), default="open")
    date_scraped = Column(DateTime, default=datetime.utcnow)


class NewsItem(Base):
    __tablename__ = "news"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    source = Column(String(200), nullable=False)
    date_published = Column(DateTime, nullable=False)
    category = Column(String(50), default="research")  # research, industry, community
    summary = Column(Text, nullable=True)
    link = Column(String(500), nullable=False, unique=True)
    date_scraped = Column(DateTime, default=datetime.utcnow)


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    organization = Column(String(300), nullable=False)
    location = Column(String(300), nullable=True)
    job_type = Column(String(50), default="research")  # research, fellowship, engineering
    deadline = Column(String(100), nullable=True)
    link = Column(String(500), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    date_scraped = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)


class PolicyUpdate(Base):
    __tablename__ = "policy_updates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    jurisdiction = Column(String(200), nullable=False)
    region = Column(String(50), nullable=False)  # us, eu, uk, global
    date_published = Column(DateTime, nullable=False)
    summary = Column(Text, nullable=True)
    link = Column(String(500), nullable=False, unique=True)
    status = Column(String(50), default="active")  # active, reference, archived
    date_scraped = Column(DateTime, default=datetime.utcnow)


class ScrapeLog(Base):
    """Tracks each scraping pipeline run and per-source results."""
    __tablename__ = "scrape_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(36), nullable=False)          # UUID grouping all sources in one run
    started_at = Column(DateTime, nullable=False)
    finished_at = Column(DateTime, nullable=True)
    status = Column(String(20), default="running")       # running, completed, partial, failed
    duration_seconds = Column(Integer, nullable=True)
    # Per-source breakdown (JSON: {source: {items_found, items_new, errors}})
    source_results = Column(JSON, default=dict)
    total_items_found = Column(Integer, default=0)
    total_items_new = Column(Integer, default=0)
    errors = Column(JSON, default=list)                  # list of error strings


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(300), nullable=False, unique=True)
    org_type = Column(String(50), nullable=False)  # lab, nonprofit, policy
    focus = Column(String(500), nullable=True)
    location = Column(String(300), nullable=True)
    description = Column(Text, nullable=True)
    link = Column(String(500), nullable=True)
    date_updated = Column(DateTime, default=datetime.utcnow)


# Database setup
DATABASE_URL = "sqlite+aiosqlite:///./safetypulse.db"

engine = create_engine(DATABASE_URL.replace("+aiosqlite", ""))
SessionLocal = sessionmaker(bind=engine)


def init_db():
    """Create all tables."""
    Base.metadata.create_all(bind=engine)
