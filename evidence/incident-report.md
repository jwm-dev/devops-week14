# Week 14 incident report
Name: 

## Timeline and telemetry
| Phase | Approximate time | Request rate (req/s) | HTTP 5xx rate (%) | p95 latency (s) | up | Alert state |
|---|---|---:|---:|---:|---:|---|
| Baseline | | | | | | |
| Incident | | | | | | |
| Recovery | | | | | | |

## Analysis (answer in your own words)
1. What user-visible impact occurred? Which evidence demonstrates it?
2. Why did `up` and liveness differ from readiness and ticket API status?
3. What was the probable root cause, and what log event or service state supported it?
4. What mitigation did you perform? How did you verify recovery and persistence?
5. SLO target is 99.9% successful ticket reads. Using your observed incident error rate, calculate the approximate burn rate; explain the units. If the panel showed no data, use the observed 503 responses and clearly state your assumption.
6. Propose one preventive improvement or actionable alert (and explain why it would help).

## Screenshot links
- [01-baseline](01-baseline.png)
- [02-target](02-target.png)
- [03-dashboard-baseline](03-dashboard-baseline.png)
- [04-incident-alert](04-incident-alert.png)
- [05-diagnosis](05-diagnosis.png)
- [06-dashboard-recovery](06-dashboard-recovery.png)
- [07-recovered-ticket](07-recovered-ticket.png)
