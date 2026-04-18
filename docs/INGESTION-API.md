# Complaint Intelligence — Ingestion API

**Version:** v1  
**Base URL:** `https://{your-host}/api/v1`  
**Authentication:** `X-API-Key: ci_<your-key>`

---

## Overview

`POST /api/v1/ingest` is the **single integration seam** for all external
complaint sources: Zendesk webhooks, email forwarders, CRM scrapers,
Salesforce flows, airline ticketing systems, debt collection portals, etc.

All requests go through the same classification and persistence pipeline as
manual file uploads. PII is redacted before storage. Usage counters are
incremented per batch.

---

## Authentication

Every request must include the `X-API-Key` header with a key issued by your
organization's admin via `POST /api/auth/api-keys`.

```
X-API-Key: ci_AbCdEf1234567890...
```

| HTTP status | Meaning |
|---|---|
| `401 Unauthorized` | Header missing or key invalid/revoked |
| `403 Forbidden` | Organization deactivated |

---

## Rate Limits

**100 requests per minute** per API key.

Exceeding the limit returns:
```
HTTP 429 Too Many Requests
```

For high-volume integrations requiring higher limits, contact your
administrator to issue additional keys and distribute load across them.

---

## POST /api/v1/ingest

### Request

**Content-Type:** `application/json`

```json
{
  "complaints": [
    {
      "text": "String — the raw complaint text (required, non-empty)",
      "metadata": {
        "any_key": "any_value"
      }
    }
  ]
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `complaints` | array | Yes | At least 1 item, max determined by rate limit / memory |
| `complaints[].text` | string | Yes | Non-empty; PII is redacted before storage |
| `complaints[].metadata` | object | No | Arbitrary key-value bag; passed through to `complaints.metadata` in the DB |

### Response — 200 OK

```json
{
  "batch_token": "550e8400-e29b-41d4-a716-446655440000",
  "total_records": 42,
  "confidence_distribution": {
    "high": 30,
    "medium": 8,
    "low": 4
  },
  "automation_rate": 0.9048,
  "exception_rate": 0.0952
}
```

| Field | Type | Notes |
|---|---|---|
| `batch_token` | UUID string | Idempotency token for this batch. Re-sending the same batch with the same token is a no-op. |
| `total_records` | int | Count of non-empty complaint texts that were classified. |
| `confidence_distribution.high` | int | Scores ≥ 0.80 — fully automated. |
| `confidence_distribution.medium` | int | Scores 0.70–0.79 — automated, flagged for spot-check. |
| `confidence_distribution.low` | int | Scores < 0.70 — human review required. |
| `automation_rate` | float 0–1 | (high + medium) / total |
| `exception_rate` | float 0–1 | low / total |

### Error responses

| Status | Condition |
|---|---|
| `400 Bad Request` | Malformed JSON or empty text strings |
| `401 Unauthorized` | Missing or invalid API key |
| `422 Unprocessable Entity` | Schema validation failure (e.g. empty `complaints` array) |
| `429 Too Many Requests` | Rate limit exceeded |
| `500 Internal Server Error` | Engine not initialised or unexpected server error |

---

## Idempotency

The `batch_token` in the response uniquely identifies a persisted batch.
If you re-send the **exact same batch** within a session, the server detects
the existing `(tenant_id, batch_token)` pair and returns a `200` without
inserting duplicate rows.

For integrations that may retry on network failure, store the `batch_token`
from the first successful response and avoid sending the same payload again
if you receive a `200`.

---

## Integration Examples

### Zendesk webhook

Configure a Zendesk webhook trigger to fire on new tickets:

```
URL:    https://your-host/api/v1/ingest
Method: POST
Headers:
  Content-Type: application/json
  X-API-Key:    ci_your_key_here
Body (Liquid template):
{
  "complaints": [
    {
      "text": "{{ticket.description}}",
      "metadata": {
        "source": "zendesk",
        "ticket_id": "{{ticket.id}}",
        "requester": "{{ticket.requester.email}}"
      }
    }
  ]
}
```

### Python client

```python
import requests

API_URL = "https://your-host/api/v1/ingest"
API_KEY = "ci_your_key_here"

def ingest(complaints: list[dict]) -> dict:
    resp = requests.post(
        API_URL,
        headers={"X-API-Key": API_KEY, "Content-Type": "application/json"},
        json={"complaints": complaints},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()

result = ingest([
    {"text": "My internet has been down for 3 days.", "metadata": {"region": "SP"}},
    {"text": "Wrong amount charged on my last bill.", "metadata": {"region": "RJ"}},
])
print(result["batch_token"])
```

### curl

```bash
curl -X POST https://your-host/api/v1/ingest \
  -H "X-API-Key: ci_your_key_here" \
  -H "Content-Type: application/json" \
  -d '{
    "complaints": [
      {
        "text": "Serviço indisponível há dois dias na minha região.",
        "metadata": {"channel": "app", "customer_id": "C-9912"}
      }
    ]
  }'
```

---

## PII Handling

All `text` fields are passed through the PII redactor **before** being written
to the database. The following Brazilian PII patterns are replaced with
bracketed labels:

| Pattern | Replacement |
|---|---|
| CPF (XXX.XXX.XXX-XX) | `[CPF]` |
| CNPJ (XX.XXX.XXX/XXXX-XX) | `[CNPJ]` |
| Email address | `[EMAIL]` |
| Brazilian phone (+55 and local) | `[PHONE]` |
| 6–12 digit account numbers | `[ACCOUNT]` |

The original unredacted text is never stored. Classification runs on the
unredacted text in memory before storage.

---

## Future Source Types

To integrate a new source type (Salesforce, ServiceNow, email forwarder),
follow the instructions in `docs/RUNBOOK.md §5 — How to add a new Source type`.
All integrations must call the `/api/v1/ingest` endpoint — do not construct
a DataFrame and call `classify_batch()` directly.
