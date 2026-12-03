# Week 14 incident report
Name: Jeffrey Gregory (JWG)

All times are local (CST, UTC−6) on 2026-12-03. Values were read from the four PromQL expressions in `docs/QUERIES.md` (the same expressions the Grafana panels use). The raw readings, taken every ~6 s, are in [telemetry-log.txt](telemetry-log.txt).

## Timeline and telemetry
| Phase | Approximate time | Request rate (req/s) | HTTP 5xx rate (%) | p95 latency (s) | up | Alert state |
|---|---|---:|---:|---:|---:|---|
| Baseline | 15:38:45 | 0.96 | 0 | 0.049 | 1 | inactive |
| Incident | 15:40:08 | 0.98 | 100 | 0.029 | 1 | firing |
| Recovery | 15:41:45 | 0.96 | 0 | 0.049 | 1 | inactive |

Event timeline:

| Time | Event |
|---|---|
| 15:36:50 | Baseline ticket "Week14 – JWG – baseline" created; `/ready` → `{"status":"ready","database":"reachable"}` |
| 15:39:04 | **Incident start:** `docker compose stop db`. `/healthz` → 200; `/`, `/ready`, `/api/tickets` → 503 |
| 15:39:05 | First `ticket_read_failed` log event (status 503, `error=database_unavailable`) |
| 15:39:21 | `HighTicketReadErrorRate` → **pending** (1-min error ratio crossed 20%) |
| ~15:39:42 | Alert → **firing** (stayed above the threshold for 20 s) |
| 15:40:08 | 1-minute window fully inside the outage: 100% errors |
| 15:40:24 | **Mitigation:** `docker compose start db` |
| 15:40:25 | Last `ticket_read_failed` event (80 failed reads in total) |
| 15:40:29 | db healthy; `/ready` and `/api/tickets` → 200. Baseline ticket still present; "Week14 – recovery" created |
| 15:41:18 | Alert back to **inactive** (rolling error ratio 5.5%, below 20%) |
| 15:41:24 | Error rate back to 0% |

The user-facing outage lasted about **80 s** (15:39:04–15:40:25). Time to detect (alert firing) was about 38 s, and the alert resolved about 54 s after the database came back, because it uses a rolling 1-minute window.

## Analysis
**1. What user-visible impact occurred? Which evidence demonstrates it?**
For about 80 seconds, users could not view or list tickets. The Help Desk home page returned HTTP 503 with "Service degraded: database unavailable", and `GET /api/tickets` returned 503 with `{"error":"database_unavailable"}`. Creating a ticket would also have failed during this time, though no create was attempted. Evidence:
- The Grafana error-rate panel rose from 0% to 100% ([06](06-dashboard-recovery.png)).
- `HighTicketReadErrorRate` fired with value 0.70 when the screenshot was taken ([04](04-incident-alert.png)).
- The app logs show 80 `ticket_read_failed` events between 21:39:05Z and 21:40:25Z ([05](05-diagnosis.png)).

Request rate stayed near 1 req/s throughout. Traffic did not drop; every request simply failed.

**2. Why did `up` and liveness differ from readiness and ticket API status?**
Each signal checks a different thing:
- `up` only means Prometheus could scrape `/metrics`. That endpoint is served from in-process counters and never touches PostgreSQL, so it kept returning 200 (the logs show `GET /metrics … 200` between the failures). `up` stayed 1 for the whole incident.
- `/healthz` (liveness) only answers "is the Flask process alive?" It also skips the database, so it returned 200. This is correct behavior: restarting the app would not have fixed anything.
- `/ready` (readiness) runs `SELECT 1` against the database, so it returned 503 (`database: unreachable`).
- `/api/tickets` is the real user path and depends on the database, so it returned 503.

A process can be alive and scrapeable while being unable to do its job. Only readiness and the RED error rate reflected what users actually saw.

**3. What was the probable root cause, and what log event or service state supported it?**
The root cause was that the PostgreSQL dependency (the `db` container) was unavailable. Evidence:
- `docker compose ps -a` showed `week14-observe-db-1` as **Exited (0)** while app, traffic, Prometheus and Grafana were all `Up`.
- The application emitted structured errors, for example `{"event": "ticket_read_failed", "level": "ERROR", "status": 503, "request_id": "5f346f91f72b", "duration_ms": 13.46, "error": "database_unavailable"}`.
- `/ready` reported `database: unreachable`.

The app itself was healthy: liveness was 200 and there were no crashes or restarts. That rules out an application bug and points to the dependency.

Latency did not rise. Failed requests returned fast: per-request `duration_ms` was 11–16 ms, and p95 settled at 0.029 s once the whole window was failures, lower than the 0.049 s baseline. A brief p95 bump to about 0.17 s happened in the first seconds after the stop, which I attribute to the first connection attempts against a database that was shutting down. Lower latency in this case does not mean better service.

**4. What mitigation did you perform? How did you verify recovery and persistence?**
I ran `docker compose start db` at 15:40:24. The application, monitoring and traffic containers were not touched. Verification:
1. Waited for the db health check to pass (healthy at 15:40:29).
2. `/ready` returned 200 `{"status":"ready","database":"reachable"}`, and `/api/tickets` returned 200.
3. Persistence: the original ticket **#1 "Week14 – JWG – baseline"** was still listed. The database's files are on the named volume `helpdesk_data`, and stopping and starting the container does not remove it.
4. Created **#2 "Week14 – recovery"** and confirmed both tickets appear ([07](07-recovered-ticket.png)), which shows writes work too.
5. Metrics: the error rate fell back to 0% by 15:41:24, and the alert returned to inactive at 15:41:18 ([06](06-dashboard-recovery.png), [06b](06b-alert-cleared.png)).

**5. SLO burn rate (target 99.9% successful ticket reads)**
- Error budget = 100% − 99.9% = **0.1%** of requests may fail.
- Observed incident error rate = **100%** (1-minute window at 15:40:08).
- Burn rate = 100% ÷ 0.1% = **1000×**.

Units: the burn rate is a unitless multiple of the "allowed" failure rate. 1× would use exactly the full error budget over the SLO period. At 1000×, a 30-day budget (30 d × 0.1% ≈ 43.2 min of total failure) would run out in about 43 minutes.

This is a short-window figure, not a 30-day compliance calculation. As an estimate assuming steady ~1 req/s traffic: the actual incident had 80 failed reads against a 30-day budget of about 2,592 failures (2,592,000 requests × 0.1%). That uses roughly **3%** of the monthly budget.

**6. Proposed preventive improvement or actionable alert**
I'd add a multi-window burn-rate SLO alert paired with a readiness-based dependency alert, replacing the single 1-minute/20% rule. For example:
- *Page* when `error ratio over 5m > 14.4 × 0.1%` **and** `error ratio over 1h > 14.4 × 0.1%`, plus a slower 6h/30m pair for ticket-level budget burn. The short window catches incidents quickly, and the long window keeps brief blips from paging.
- Add a traffic-volume guard (`sum(rate(helpdesk_requests_total[5m])) > 0.1`) so a 1-request window can't trigger the alert.
- Add a readiness or dependency probe, for example blackbox-exporter on `/ready`, or a `helpdesk_db_up` gauge exported by the app, with an annotation that names the likely cause and links a runbook ("check `docker compose ps db`; start db").

This helps because the incident showed that `up` and liveness stay green during a dependency outage. Alerting on user-facing error-budget burn and on readiness detects the real impact and points the on-call engineer at the database right away. On the prevention side, the `db` service should have `restart: unless-stopped` (or run as a managed or replicated PostgreSQL) so a stopped database recovers without a human.

## Screenshot links
- [01-baseline](01-baseline.png)
- [02-target](02-target.png)
- [03-dashboard-baseline](03-dashboard-baseline.png)
- [04-incident-alert](04-incident-alert.png)
- [05-diagnosis](05-diagnosis.png) (raw text: [05-diagnosis.txt](05-diagnosis.txt))
- [06-dashboard-recovery](06-dashboard-recovery.png)
- [06b-alert-cleared](06b-alert-cleared.png) (supplementary: alert inactive after recovery)
- [07-recovered-ticket](07-recovered-ticket.png)

## Environment notes
- Host: Arch Linux, Docker Engine 29.9.3, Compose 5.7.1. Docker commands were run with `sudo` because the new `docker` group membership hadn't taken effect in the session yet.
- The host firewall drops forwarded traffic from containers to the internet, so `pip install` inside `docker compose build` failed with a DNS error. The image was built with `docker build --network host -t week14-observe-app .` (tagged for both `app` and `traffic`), then the stack was started with `docker compose up -d --no-build`. No project files were changed.
- Screenshots were captured from the live lab with headless Chromium (Playwright). The terminal evidence in 05 is the real command output rendered to an image.
