# Week 14 | Help Desk Observability Lab

SDI 4213-980. Individual exercise (45–60 minutes, excluding installation/image downloads). See `docs/Week14_Exercise.docx` for full instructions. This stand-alone starter uses Docker Compose rather than a Kubernetes cluster to fit the time limit. No paid service or account is needed for the runtime.

## Preflight (before class)

Start Docker Desktop (Linux containers). From the extracted repository root:

```sh
docker compose version
docker compose pull db prometheus grafana
docker compose build
docker compose config --quiet
```

If using a GitHub template, create a repository with **Use this template**, then clone it. Otherwise extract the ZIP, create an empty GitHub repository, `git init`, `git add .`, `git commit -m "Week 14 starter"`, `git branch -M main`, `git remote add origin YOUR_REPO_URL`, `git push -u origin main`. Do not initialize a second repo inside a repo. Work on branch `week14-observability` and submit the PR plus evidence.

## Run the lab

```sh
docker compose up -d
docker compose ps
```

* Help Desk: http://localhost:8014
* Liveness: http://localhost:8014/healthz
* Readiness: http://localhost:8014/ready
* Prometheus targets: http://localhost:9014/targets
* Prometheus alerts: http://localhost:9014/alerts
* Grafana dashboard: http://localhost:3014/d/week14-helpdesk

The traffic service automatically generates one low-rate request per second to the ticket-list API, and Prometheus samples every 5 seconds. Wait about 60 seconds before interpreting the one-minute rates. The dashboard is provisioned automatically and accessible as an anonymous viewer; all exposed ports are bound to loopback. Credentials are disposable local lab values only. Never expose this development stack to the internet or enter real ticket data.

Complete the student instructions in order. Use `evidence/incident-report.md` and save your own screenshots in `evidence/`. Stop only this lab's database for the controlled incident. Never stop another project's services.

## Cleanup

`docker compose down` stops this stack and retains its named volumes. Do **not** add `-v` until you have verified persistence and submitted evidence. Optional after grading: `docker compose down -v` deletes this project's database and Prometheus history.

## Reference documentation

- https://prometheus.io/docs/prometheus/latest/querying/basics/
- https://prometheus.io/docs/prometheus/latest/querying/functions/
- https://grafana.com/docs/grafana/latest/administration/provisioning/
