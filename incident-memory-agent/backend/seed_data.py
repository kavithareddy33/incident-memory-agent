"""Synthetic but realistic incidents with deliberate recurring patterns:
 - Redis pool exhaustion (restart FAILS, raising max_connections WORKS)
 - Friday-afternoon deploys on payments-api causing trouble
 - Expired TLS certs on auth-gateway
Extend to 25-30 incidents with your LLM before the demo (see README)."""

INCIDENTS = [
    {"id": "INC-1001", "date": "2026-01-09", "service": "payments-api", "severity": "SEV2",
     "alert": "p99 latency > 4s, 5xx rate 6%", "symptoms": "Timeouts on /charge, DB CPU normal",
     "root_cause": "Redis connection pool exhausted (max_connections=50) after traffic spike",
     "fixes_tried": [{"action": "Restart payments-api pods", "worked": False},
                     {"action": "Raise Redis max_connections to 200", "worked": True}],
     "minutes_to_resolve": 52, "context_note": "Deploy happened Friday 16:40 shortly before."},
    {"id": "INC-1002", "date": "2026-01-22", "service": "auth-gateway", "severity": "SEV1",
     "alert": "TLS handshake failures, login 100% failing", "symptoms": "x509: certificate has expired",
     "root_cause": "Internal TLS cert expired; renewal cron silently failing",
     "fixes_tried": [{"action": "Rotate cert via cert-manager manual renew", "worked": True}],
     "minutes_to_resolve": 18, "context_note": "Add expiry alert at 14 days."},
    {"id": "INC-1003", "date": "2026-02-06", "service": "payments-api", "severity": "SEV2",
     "alert": "Error rate 9% after deploy v2.41", "symptoms": "NullPointer in refund handler",
     "root_cause": "Regression in v2.41 refund path, shipped Friday 17:05",
     "fixes_tried": [{"action": "Rollback to v2.40", "worked": True}],
     "minutes_to_resolve": 25, "context_note": "Friday late deploy; low reviewer coverage."},
    {"id": "INC-1004", "date": "2026-02-19", "service": "search-service", "severity": "SEV3",
     "alert": "Elasticsearch heap > 90%, slow queries", "symptoms": "GC pauses, query timeouts",
     "root_cause": "Unbounded wildcard queries from a new client",
     "fixes_tried": [{"action": "Add more ES nodes", "worked": False},
                     {"action": "Rate-limit and block wildcard prefix queries", "worked": True}],
     "minutes_to_resolve": 70, "context_note": ""},
    {"id": "INC-1005", "date": "2026-03-06", "service": "checkout-web", "severity": "SEV2",
     "alert": "Redis timeout errors, cart service 503", "symptoms": "ERR max number of clients reached",
     "root_cause": "Redis connection pool exhaustion again, pool leak in cart client v1.8",
     "fixes_tried": [{"action": "Restart cart pods", "worked": False},
                     {"action": "Raise Redis max_connections and pin cart client to v1.7", "worked": True}],
     "minutes_to_resolve": 38, "context_note": "Same signature as INC-1001."},
    {"id": "INC-1006", "date": "2026-03-20", "service": "payments-api", "severity": "SEV2",
     "alert": "Latency spike and 5xx after Friday deploy v2.47", "symptoms": "Queue backlog, retries storm",
     "root_cause": "Missing DB index in migration shipped Friday 16:55",
     "fixes_tried": [{"action": "Scale replicas x2", "worked": False},
                     {"action": "Rollback and apply index manually", "worked": True}],
     "minutes_to_resolve": 61, "context_note": "Third payments-api incident tied to a Friday-afternoon deploy."},
]
