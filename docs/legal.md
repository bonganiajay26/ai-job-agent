# Security & Legal Considerations

## ⚠️ Important Disclaimers

### Terms of Service Compliance
Each job portal has its own Terms of Service governing automated access. **Users are solely responsible** for ensuring their use of this tool complies with the ToS of each platform. Key points:

| Platform | Automation Policy | Recommended Approach |
|----------|------------------|---------------------|
| LinkedIn | Prohibits automated scraping without API | Use official LinkedIn Jobs API |
| Indeed | Rate-limited scraping allowed for personal use | Respect robots.txt, use delays |
| Glassdoor | API access required for commercial use | Apply via Glassdoor API |
| RemoteOK | Public JSON API available | Use `/api` endpoint directly |
| WeWorkRemotely | RSS feed available | Use RSS endpoint |

### Recommended: Use Official APIs
Where possible, replace the scraping adapters with official job board APIs to stay compliant:
- LinkedIn Jobs API (requires partner approval)
- Indeed Publisher API
- Glassdoor API

---

## Security

### PII Handling
- Resume data contains sensitive PII (name, email, phone, employment history)
- Enable `ENCRYPT_RESUME_DATA=true` to AES-256 encrypt resume text at rest
- Never log PII to Celery logs or stdout
- Set `DATA_RETENTION_DAYS` to auto-purge old records

### Credential Security
- Job portal passwords in `.env` are encrypted at rest using OS keyring in production
- Never commit `.env` to version control — use Kubernetes Secrets or HashiCorp Vault
- OAuth2 flows are preferred over password storage

### Network Security
- All external HTTP requests use HTTPS
- User-agent rotation reduces fingerprinting
- Configurable rate limiting prevents IP bans
- Respect `robots.txt` — the scraper checks `SCRAPING_DELAY_SECONDS` between requests

### API Security
- JWT authentication protects all API endpoints
- CORS configured to known dashboard origin only
- Rate limiting via middleware (add `slowapi` for production)
- SQL injection prevented by SQLAlchemy ORM parameterized queries

---

## Ethical Use

This tool is intended for **personal job searching only**. Do not:
- Use it to mass-apply to jobs you are unqualified for
- Run it for other people without their explicit consent
- Use it to harvest job data for resale
- Bypass CAPTCHA or anti-bot measures
- Apply to jobs on behalf of someone else without authorization

---

## Data Retention

Configure automatic data purging:

```bash
DATA_RETENTION_DAYS=90  # delete applications older than 90 days
```

Or run the purge script manually:

```bash
python scripts/purge_old_data.py --days 90
```
