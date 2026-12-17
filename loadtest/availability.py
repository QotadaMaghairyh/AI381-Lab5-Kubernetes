"""Short, marked availability drill run from one lab pod after the temporary GitOps rollout."""

import http.client
import json
import sys
import time
from collections import Counter

payload = sys.stdin.buffer.read()


def prediction(host, marked):
    client = http.client.HTTPConnection(host, 8000, timeout=5)
    headers = {"Content-Type": "application/json"}
    if marked:
        headers["X-AI381-Drill"] = "unavailable"
    client.request("POST", "/predict", payload, headers)
    response = client.getresponse()
    body = json.load(response)
    client.close()
    expected = 503 if marked else 200
    if response.status != expected or (marked and body.get("detail") != "Controlled availability drill"):
        raise RuntimeError(f"Expected {expected} for marked={marked}, received {response.status}")
    return response.status


if not sys.argv[1:]:
    raise SystemExit("Pass the ready churn-api pod IPs to initialize both counters.")
for ip in sys.argv[1:]:
    print(ip, prediction(ip, False), prediction(ip, True))

# These counters first appear on their first response. Wait for a baseline scrape.
time.sleep(23)
counts = Counter()
for i in range(90):
    counts[prediction("churn-api.default.svc", i % 3 == 0)] += 1
    if i % 15 == 14:
        print(time.strftime("%FT%TZ", time.gmtime()), dict(counts))
    time.sleep(0.7)
