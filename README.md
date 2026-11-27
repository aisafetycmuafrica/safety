# SafetyPulse — AI Safety Aggregation Platform

**The pulse of AI Safety.** Latest papers, conference deadlines, news, jobs, policy updates, and organization directory — all in one place.

## Architecture

```
safetypulse/
├── backend/                  # Python FastAPI backend
│   ├── api/main.py          # API endpoints
│   ├── scrapers/            # Data collection scrapers
│   │   ├── arxiv_scraper.py      # arXiv + Semantic Scholar papers
│   │   ├── news_scraper.py       # RSS feeds + blog aggregation
│   │   ├── conference_scraper.py # Conference deadline tracking
│   │   └── jobs_scraper.py       # Job & fellowship listings
│   ├── models/database.py   # SQLAlchemy models + SQLite/PostgreSQL
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                 # Next.js 14 frontend
│   ├── src/
│   │   ├── app/             # App Router pages
│   │   ├── components/      # React components
│   │   └── lib/api.ts       # API client
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml        # Full-stack orchestration
└── .env.example             # Environment variables template
```

## Features

| Section | Data Sources | Update Frequency |
|---------|-------------|-----------------|
| **Papers** | arXiv API, Semantic Scholar API | Daily |
| **Conferences** | AI deadline trackers, conference websites | Daily |
| **News** | RSS feeds from 11+ AI safety orgs | Daily |
| **Jobs** | aisafetycareers.com, 80,000 Hours, org career pages | Daily |
| **Policy** | Government sites, regulatory trackers | Daily |
| **Organizations** | Curated directory of 15+ AI safety orgs | Weekly |

## Quick Start

### Option 1: Docker (Recommended)

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API docs: http://localhost:8000/docs

### Option 2: Manual Setup

**Backend:**

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/papers` | GET | AI safety papers (filter by `tag`, `source`) |
| `/api/conferences` | GET | Conference deadlines (filter by `conf_type`) |
| `/api/news` | GET | News and blog posts (filter by `category`) |
| `/api/jobs` | GET | Job listings (filter by `job_type`) |
| `/api/policy` | GET | Policy updates (filter by `region`) |
| `/api/organizations` | GET | Organization directory (filter by `org_type`) |
| `/api/stats` | GET | Platform statistics |
| `/api/scrape` | POST | Trigger manual scrape |
| `/api/health` | GET | Health check |

## Data Sources

### Papers
- **arXiv API**: Searches cs.AI, cs.LG, cs.CL categories for safety-related papers
- **Semantic Scholar API**: Cross-references and citation data
- Auto-tagged: alignment, interpretability, robustness, governance

### News
RSS feeds from: Anthropic, DeepMind, OpenAI, Alignment Forum, LessWrong, MIRI, CAIS, GovAI, 80,000 Hours, Future of Life Institute, AI Safety Camp

### Conferences
Tracked: NeurIPS, ICML, ICLR, AAAI, SaTML, FAccT, AIES, and safety-focused workshops

### Jobs
Scraped from: AI Safety Careers, 80,000 Hours, plus career pages from Anthropic, OpenAI, DeepMind, Redwood Research, ARC, MIRI, CAIS

## Deployment

### Vercel (Frontend)
```bash
cd frontend
npx vercel --prod
```

### Railway / Fly.io (Backend)
```bash
cd backend
# Railway
railway up

# Fly.io
fly launch
fly deploy
```

### Environment Variables
See `.env.example` for all configuration options.

## Tech Stack

- **Frontend**: Next.js 14, React 18, TypeScript, Tailwind CSS
- **Backend**: Python 3.12, FastAPI, SQLAlchemy, APScheduler
- **Scraping**: httpx, BeautifulSoup4, feedparser
- **Database**: SQLite (dev) / PostgreSQL (prod)
- **Deployment**: Docker, Vercel, Railway

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add your scraper or feature
4. Submit a pull request

## License

MIT

---

Built by Dev Nyong | CMU-Africa | ASICA

<!-- https://www.firecrawl.dev/student-program' -->