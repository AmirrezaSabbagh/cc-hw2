# Lab queue

From the repository root, using Linux or WSL:
```bash
cd part2
python -m pip install -r requirements-dev.txt
pytest
```
HTTP bodies are plain text. GET /health => 200 ok; POST /join with JSON {"name":"Ali"} => 200 ticket; POST /next => 200 first name or 404 empty. Names are trimmed, 1–40 characters, no line breaks.

## Single service
```bash
cp .env.example .env
 docker compose -p cc-single -f compose.single.yaml up -d --build
```
Use Postman collection in `postman/` and `http://localhost:8000`. Stop using `docker compose -p cc-single -f compose.single.yaml down` (retains data).

## Three replicas
```bash
docker compose -p cc-race up -d --build --scale app=3 app
docker compose -p cc-race up -d --no-deps proxy
docker compose -p cc-race restart proxy
python tools/concurrent_join.py --url http://localhost:8000 --drain
python tools/concurrent_next.py --url http://localhost:8000
docker compose -p cc-race logs proxy
```
Use a fresh disposable project/volume for each experiment. Never run these destructive drain tests against real data. To clear only the disposable project: `docker compose -p cc-race down -v`. For the unlocked version use the commit identified in the report or git log; use a different worktree and project name. After scaling/recreating replicas, restart proxy to refresh DNS.

## Bonus: Redis and Prometheus
```bash
docker compose -p cc-bonus -f compose.bonus.yaml up -d --build --scale app=3 app
docker compose -p cc-bonus -f compose.bonus.yaml up -d --scale app=3
docker compose -p cc-bonus -f compose.bonus.yaml restart proxy
python tools/concurrent_join.py --url http://localhost:8000 --drain
python tools/concurrent_next.py --url http://localhost:8000
```
AOF with `appendfsync always` syncs each write; no guarantee against disk failure. `RPUSH` returns the new length, `LPOP` returns first name. Redis and exporter are internal only. DB_PASSWORD may be set locally in `.env`; do not commit real passwords. Prometheus: http://localhost:9090/targets. Three app targets and one exporter expected.

Queries (graph mode):
```
sum(rate(http_requests_total{job="app",route!="/metrics"}[1m]))
sum by(status)(rate(http_requests_total{job="app",status=~"4..|5.."}[1m]))
sum(rate(http_request_duration_seconds_sum{job="app",route!="/metrics"}[1m])) / sum(rate(http_request_duration_seconds_count{job="app",route!="/metrics"}[1m]))
histogram_quantile(0.95,sum by(le)(rate(http_request_duration_seconds_bucket{job="app",route!="/metrics"}[1m])))
max(queue_length{job="app"})
up{job="db"}
redis_up
redis_memory_used_bytes
rate(redis_commands_processed_total[1m])
```
Verify exact exporter metric names in Prometheus before reporting. `max` rather than `sum` avoids triple-counting the shared queue. `up` measures scraping, not database health. `queue_db_up` shows app connectivity. The 400/404 errors are separate from 503 database outages. Stop and start `db` during load; wait for scrapes and check recovery. Do not retry mutation requests after ambiguous timeout.
