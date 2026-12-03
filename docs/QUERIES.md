# PromQL reference
Use the Prometheus query page at http://localhost:9014 (Query / Graph).

| Question | Expression |
|---|---|
| Is the metrics endpoint reachable? | `up{job="helpdesk"}` |
| Request rate (requests/s) | `sum(rate(helpdesk_requests_total[1m]))` |
| Error rate (%) | `100 * sum(rate(helpdesk_requests_total{status=~"5.."}[1m])) / sum(rate(helpdesk_requests_total[1m]))` |
| Estimated p95 latency (seconds) | `histogram_quantile(0.95, sum by (le) (rate(helpdesk_request_duration_seconds_bucket[1m])))` |

Only `/api/tickets` is instrumented for these RED signals. Browser page views, probes, scrapes and ticket writes are not in the request denominator. `up` measures scrape success, not user-facing health. A one-minute window is intentionally short for class; production needs a suitable longer window and traffic-volume guard. During database failure latency may fall because requests fail fast, or rise due to connection timeouts. Do not infer improved service from lower failed-request latency.

# If something fails
- `docker compose ps -a`; `docker compose logs --tail=30 app db prometheus grafana traffic`
- If a port is already used, stop only your own conflicting lab, or edit the HOST port mapping and use its new URL. Keep the container ports unchanged.
- If Grafana is unavailable, use the Prometheus query graph for the same expressions and collect equivalent evidence. An alert must be checked in Prometheus, not Grafana.
- If no samples appear, ensure `traffic` is running and the target is UP; wait at least one minute and refresh.
- If the database will not authenticate after changing the demo password, revert to the original password. PostgreSQL initializes credentials only when the volume is empty.
- Never use `down -v` to fix a transient database incident.
