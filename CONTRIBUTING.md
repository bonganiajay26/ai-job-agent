# Contributing

## Development Setup

```bash
git clone https://github.com/your-org/ai-job-agent.git
cd ai-job-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
playwright install chromium
cp .env.example .env
# Edit .env with your keys
docker-compose up -d postgres redis
alembic upgrade head
uvicorn api.main:app --reload
```

## Code Style

- Format: `ruff format .`
- Lint: `ruff check .`
- Types: `mypy agents/ api/ core/ tasks/`
- Tests: `pytest tests/ -v`

## Adding a New Agent

1. Create `agents/my_new_agent/agent.py`
2. Inherit from `BaseAgent`
3. Implement `async def run(self, ...)` 
4. Register in `agents/__init__.py`
5. Wire into `tasks/celery_tasks.py`
6. Add unit tests in `tests/unit/`

## Pull Request Checklist

- [ ] Tests pass (`pytest tests/`)
- [ ] Linting passes (`ruff check .`)
- [ ] New agent has at least 3 unit tests
- [ ] `.env.example` updated if new config added
- [ ] Legal implications of new scrapers considered
