"""
test_multiagent.py — Manual integration test for POST /api/generate-briefing.

Usage (with the backend server already running):
    cd backend
    source venv/bin/activate
    python test_multiagent.py

The dummy payload mirrors exactly what ExecutiveWarRoom.jsx sends:
  - total_records   int
  - automation_rate float  (0–1)
  - risk_distribution list[{tier, count}]  ← returned as a list by api_service.py
  - top_categories  list[{category, count}]
"""

import json
import requests

ENDPOINT = "http://127.0.0.1:8000/api/generate-briefing"

PAYLOAD = {
    "total_records": 1240,
    "automation_rate": 0.87,
    "risk_distribution": [
        {"tier": "Critical Churn Risk", "count": 312},
        {"tier": "Revenue Risk",        "count": 228},
        {"tier": "CX Friction",         "count": 415},
        {"tier": "Standard Inquiry",    "count": 285},
    ],
    "top_categories": [
        {"category": "Cancelamento",                    "count": 198},
        {"category": "Contestação de Fatura",           "count": 165},
        {"category": "Falha de Rede mapeada com QA",    "count": 143},
        {"category": "Price Up",                        "count": 122},
        {"category": "Quebra de Fidelização",           "count": 114},
        {"category": "Outbound",                        "count": 98},
        {"category": "GRE",                             "count": 87},
        {"category": "Inadimplência",                   "count": 76},
        {"category": "Churn Pré Pago",                  "count": 71},
        {"category": "CRC",                             "count": 66},
    ],
}

def main():
    print(f"POST {ENDPOINT}")
    print(f"Payload:\n{json.dumps(PAYLOAD, indent=2, ensure_ascii=False)}\n")

    try:
        response = requests.post(ENDPOINT, json=PAYLOAD, timeout=30)
    except requests.exceptions.ConnectionError:
        print("ERROR: Could not connect. Is the backend server running on port 8000?")
        return

    print(f"Status: {response.status_code}")
    try:
        body = response.json()
        print(f"Response:\n{json.dumps(body, indent=2, ensure_ascii=False)}")
    except ValueError:
        print(f"Response (raw):\n{response.text}")

if __name__ == "__main__":
    main()
