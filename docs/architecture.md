# System Architecture

## Multi-Agent Workflow

```
User uploads resume (PDF/DOCX)
         │
         ▼
┌─────────────────────────┐
│  1. ResumeAnalysisAgent │  PyMuPDF + spaCy + GPT-4o
│  → Structured profile   │  Stored in PostgreSQL
│  → FAISS embedding      │  Indexed for semantic search
└────────────┬────────────┘
             │ (Celery task dispatched)
             ▼
┌─────────────────────────┐
│  2. JobDiscoveryAgent   │  Playwright + httpx + BS4
│  → Indeed, RemoteOK,   │  Concurrent async scrapers
│    WeWorkRemotely       │  Rate-limited, UA-rotated
└────────────┬────────────┘
             │
             ▼
┌─────────────────────────┐
│  3. JobMatchingAgent    │  SentenceTransformers
│  → Semantic similarity  │  FAISS cosine search
│  → Keyword overlap      │  Jaccard fallback
│  → ≥70% filter          │  Composite weighted score
└────────────┬────────────┘
             │ (only matched jobs proceed)
             ▼
    ┌────────┴──────────┐
    ▼                   ▼
┌──────────────┐  ┌──────────────────┐
│  4. Resume   │  │  6. Cover Letter │
│  Optimizer   │  │  Generator       │
│  GPT-4o      │  │  GPT-4o          │
│  → PDF gen   │  │  → PDF gen       │
└──────┬───────┘  └────────┬─────────┘
       │                   │
       ▼                   │
┌──────────────┐           │
│  5. ATS      │           │
│  Compliance  │           │
│  → Score≥70  │           │
│  → Issues    │           │
└──────┬───────┘           │
       │                   │
       └─────────┬─────────┘
                 ▼
┌────────────────────────────┐
│  7. ApplicationAutomation  │  Playwright headless
│  → Form fill               │  File upload
│  → Submit                  │  Status logging
└────────────┬───────────────┘
             │
             ▼
┌─────────────────────────┐
│  8. TrackingAnalytics   │  PostgreSQL + Pandas
│  → Log application      │  KPI computation
│  → Update status        │  Timeline charts
└────────────┬────────────┘
             │
      ┌──────┴──────┐
      ▼             ▼
┌──────────┐  ┌────────────────┐
│  9. Learn│  │ 10. Alternative│
│  Strategy│  │  Opportunity   │
│  GPT-4o  │  │  GPT-4o        │
│  → Gaps  │  │  → Competitors │
│  → Courses  │  → Similar cos │
└──────────┘  └────────────────┘
```

## Matching Algorithm

The composite match score uses three weighted signals:

```
score = (semantic × 0.50) + (skill_overlap × 0.30) + (title_match × 0.20)
```

| Signal | Method | Weight |
|--------|--------|--------|
| Semantic similarity | SentenceTransformer cosine (FAISS dot product on L2-normalised vectors) | 50% |
| Skill overlap | Intersection over union on extracted skill tags | 30% |
| Title match | SentenceTransformer cosine on job title vs. candidate's last title | 20% |

Jobs below 0.70 (configurable) are discarded before the optimization pipeline.

## Data Flow

```
resume PDF → [ResumeAnalysis] → profile dict
                                     ↓
                              [FAISS upsert]
                                     
job listing → [JobDiscovery] → job dict
                                     ↓
                              [FAISS upsert]

profile + jobs → [JobMatching] → matched_jobs (scored)

matched_job + profile → [ResumeOptimizer] → tailored PDF
tailored PDF → [ATSCompliance] → {score, issues, passed}
profile + job → [CoverLetter] → letter PDF

job + PDFs → [ApplicationAutomation] → {status: applied}
application → [TrackingAnalytics] → DB row
```

## Database Schema

```sql
candidate_profiles  -- parsed resume + structured profile
jobs                -- all discovered jobs with match_score
applications        -- submitted applications with status tracking
pipeline_runs       -- audit log of each pipeline execution
```

## Technology Choices

| Concern | Choice | Reason |
|---------|--------|--------|
| Embeddings | `all-MiniLM-L6-v2` | Fast, 384-dim, good semantic quality |
| Vector store | FAISS (local) / Pinecone (prod) | Swap via env flag |
| LLM | GPT-4o | Best instruction following for JSON output |
| Browser automation | Playwright | Faster than Selenium, better async support |
| Task queue | Celery + Redis | Battle-tested, good visibility via Flower |
| API | FastAPI | Async-native, auto OpenAPI docs |
