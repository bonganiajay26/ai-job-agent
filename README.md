# 🤖 AI Job Application Agent

A fully autonomous, production-ready multi-agent system that continuously searches for jobs, optimizes resumes, and submits applications with minimal human intervention.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        ORCHESTRATION LAYER                          │
│                     Celery + Redis Task Queue                       │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
    ┌──────────────────────────▼──────────────────────────┐
    │                   AGENT PIPELINE                     │
    │                                                      │
    │  ┌─────────┐    ┌─────────┐    ┌─────────────────┐  │
    │  │ Resume  │    │  Job    │    │  Job Matching   │  │
    │  │Analysis │───▶│Discovery│───▶│  Agent (≥70%)   │  │
    │  │ Agent   │    │ Agent   │    │                 │  │
    │  └─────────┘    └─────────┘    └────────┬────────┘  │
    │                                         │           │
    │  ┌──────────────────────────────────────▼────────┐  │
    │  │              APPLICATION PIPELINE              │  │
    │  │                                                │  │
    │  │  ┌──────────┐  ┌──────────┐  ┌─────────────┐  │  │
    │  │  │ Resume   │  │   ATS    │  │Cover Letter │  │  │
    │  │  │Optimizer │─▶│Compliance│─▶│ Generator   │  │  │
    │  │  └──────────┘  └──────────┘  └──────┬──────┘  │  │
    │  │                                      │         │  │
    │  │              ┌───────────────────────▼──────┐  │  │
    │  │              │  Application Automation Agent │  │  │
    │  │              └───────────────────────┬──────┘  │  │
    │  └──────────────────────────────────────┼─────────┘  │
    │                                         │            │
    │  ┌──────────────────────────────────────▼──────────┐ │
    │  │           ANALYTICS & LEARNING LAYER             │ │
    │  │  Tracking Agent │ Learning Agent │ Alt Opp Agent │ │
    │  └──────────────────────────────────────────────────┘ │
    └─────────────────────────────────────────────────────┘
```

## Repository Structure

```
ai-job-agent/
├── agents/                          # All 10 agent modules
│   ├── base_agent.py                # Abstract base class
│   ├── resume_analysis/             # Resume parsing & profiling
│   ├── job_discovery/               # Multi-portal job scraping
│   ├── job_matching/                # Semantic similarity matching
│   ├── resume_optimization/         # LLM-powered tailoring
│   ├── ats_compliance/              # ATS simulation & validation
│   ├── cover_letter/                # Cover letter generation
│   ├── application_automation/      # Browser automation
│   ├── tracking_analytics/          # Application DB & metrics
│   ├── learning_strategy/           # Pattern analysis & upskilling
│   └── alternative_opportunity/     # Company & role discovery
├── api/                             # FastAPI REST layer
│   ├── main.py
│   └── routes/
├── core/                            # Shared infrastructure
│   ├── config.py                    # Settings & env vars
│   ├── database.py                  # SQLAlchemy + async PG
│   ├── embeddings.py                # FAISS vector store
│   └── llm.py                       # OpenAI client wrapper
├── models/                          # Pydantic & SQLAlchemy models
├── tasks/                           # Celery task definitions
├── dashboard/                       # Next.js frontend
├── infrastructure/
│   ├── docker/
│   ├── kubernetes/
│   └── terraform/
├── tests/
├── docs/
├── docker-compose.yml
└── requirements.txt
```

## Quick Start

### Prerequisites
- Python 3.11+
- Docker & Docker Compose
- Node.js 18+ (dashboard)
- OpenAI API key
- PostgreSQL 15

### 1. Clone & Configure

```bash
git clone https://github.com/your-org/ai-job-agent.git
cd ai-job-agent
cp .env.example .env
# Edit .env with your API keys
```

### 2. Run with Docker Compose

```bash
docker-compose up -d
```

This starts:
- FastAPI backend on `http://localhost:8000`
- Next.js dashboard on `http://localhost:3000`
- PostgreSQL database
- Redis for Celery
- Celery worker
- Flower (task monitor) on `http://localhost:5555`

### 3. Upload Your Resume

```bash
curl -X POST http://localhost:8000/api/v1/resume/upload \
  -F "file=@your_resume.pdf"
```

### 4. Start the Agent Pipeline

```bash
curl -X POST http://localhost:8000/api/v1/pipeline/start \
  -H "Content-Type: application/json" \
  -d '{"search_terms": ["Python Engineer", "Backend Developer"], "locations": ["Remote", "New York"], "min_match_score": 0.70}'
```

### 5. Monitor Progress

Open `http://localhost:3000` for the real-time dashboard.

---

## Agent Details

| Agent | Purpose | Key Tech |
|-------|---------|----------|
| Resume Analysis | Parse PDF/DOCX, extract structured profile | PyMuPDF, spaCy |
| Job Discovery | Scrape LinkedIn, Indeed, Glassdoor, Remote.co | Playwright, BeautifulSoup |
| Job Matching | Semantic similarity ≥70% threshold | Sentence Transformers, FAISS |
| Resume Optimization | LLM-powered keyword tailoring | OpenAI GPT-4o |
| ATS Compliance | Simulate ATS scoring, detect issues | Custom parser |
| Cover Letter | Context-aware letter generation | OpenAI GPT-4o |
| App Automation | Form filling, file upload | Playwright |
| Tracking & Analytics | Application DB, KPI metrics | PostgreSQL, Pandas |
| Learning Strategy | Skill gap analysis, course recommendations | OpenAI, APIs |
| Alt Opportunity | Competitor & similar company discovery | OpenAI, web search |

---

## API Reference

See [docs/api.md](docs/api.md) for the full OpenAPI spec.

Base URL: `http://localhost:8000/api/v1`

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/resume/upload` | Upload and parse resume |
| GET | `/resume/profile` | Get structured candidate profile |
| POST | `/pipeline/start` | Start full agent pipeline |
| GET | `/jobs` | List discovered jobs |
| GET | `/applications` | List all applications |
| GET | `/analytics/summary` | KPI dashboard data |
| POST | `/strategy/refresh` | Re-run learning agent |

---

## Security & Legal

- **Rate limiting** on all job portals — respects `robots.txt`
- **PII encryption** — resume data encrypted at rest (AES-256)
- **No credential storage** — OAuth flows only for portal APIs
- **Terms of Service** — users are responsible for compliance with each job portal's ToS
- **Data retention** — configurable auto-purge policy

---

## Roadmap

- [ ] LinkedIn OAuth API integration (official)
- [ ] Interview scheduling automation
- [ ] Salary negotiation agent
- [ ] Multi-language resume support
- [ ] Mobile push notifications
- [ ] Slack / Discord webhook alerts
- [ ] Fine-tuned cover letter model
- [ ] Browser extension for one-click apply

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). PRs welcome!

## License

MIT — see [LICENSE](LICENSE).
