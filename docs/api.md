# API Reference

Base URL: `http://localhost:8000/api/v1`

Interactive docs: `http://localhost:8000/api/v1/docs`

---

## Resume

### `POST /resume/upload`

Upload and parse a PDF or DOCX resume.

**Request:** `multipart/form-data`
- `file` — PDF or DOCX file

**Response:**
```json
{
  "message": "Resume parsed successfully",
  "profile": {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "skills": ["Python", "FastAPI", "Docker"],
    "experience": [...],
    "education": [...]
  }
}
```

### `GET /resume/profile`

Retrieve the most recently parsed candidate profile.

---

## Pipeline

### `POST /pipeline/start`

Start the full agent pipeline asynchronously.

**Request:**
```json
{
  "search_terms": ["Python Engineer", "Backend Developer"],
  "locations": ["Remote", "New York"],
  "min_match_score": 0.70,
  "max_jobs": 50
}
```

**Response:**
```json
{
  "message": "Pipeline started",
  "task_id": "abc-123",
  "config": {...}
}
```

### `GET /pipeline/status/{task_id}`

Check pipeline execution status.

**Response:**
```json
{
  "task_id": "abc-123",
  "status": "SUCCESS",
  "result": {
    "jobs_discovered": 87,
    "jobs_matched": 23,
    "applications_submitted": 18
  }
}
```

### `GET /pipeline/runs`

List the 20 most recent pipeline runs.

---

## Jobs

### `GET /jobs`

List discovered jobs with optional filters.

**Query params:**
- `platform` — filter by platform (indeed, remoteok, weworkremotely)
- `remote` — true/false
- `min_score` — minimum match score (0.0–1.0)
- `limit` / `offset` — pagination

### `GET /jobs/{job_id}`

Get a single job by ID.

---

## Applications

### `GET /applications`

List all applications.

**Query params:**
- `status` — applied | interview | rejected | offer | withdrawn
- `limit` / `offset`

### `PATCH /applications/{job_id}/status`

Update an application's status (e.g., after receiving an interview invite).

**Request:**
```json
{
  "status": "interview",
  "notes": "Phone screen scheduled for 2024-06-15"
}
```

### `GET /applications/analytics/summary`

Returns full KPI dashboard data.

**Response:**
```json
{
  "total_applications": 142,
  "status_breakdown": {"applied": 98, "interview": 22, "rejected": 19, "offer": 3},
  "interview_rate": 0.1761,
  "rejection_rate": 0.1338,
  "response_rate": 0.3099,
  "avg_response_days": 4.2,
  "avg_match_score": 0.783,
  "platform_performance": {...},
  "best_resume_versions": {...},
  "applications_timeline": {"2024-06-01": 5, "2024-06-02": 8}
}
```

---

## Strategy

### `POST /strategy/refresh`

Re-run the Learning Strategy Agent against all application history.

**Response:**
```json
{
  "skill_gaps": ["Terraform", "Go"],
  "recommended_courses": [
    {"title": "HashiCorp Terraform Associate", "platform": "Udemy", "priority": "high"}
  ],
  "portfolio_projects": [...],
  "strategy_adjustments": ["Target Series B startups, not FAANG"],
  "summary": "..."
}
```

---

## Health & Metrics

### `GET /health`

Returns `{"status": "ok"}`.

### `GET /metrics`

Prometheus metrics endpoint (scrape target for Grafana).
