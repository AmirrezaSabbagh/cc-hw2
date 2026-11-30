# Cloud Computing HW2 — Fall 1405
Amirreza Sabagh | 40231063

- `part1/`: full/slim Docker images, cache, build secret demo.
- `part2/`: file FIFO API, Compose, scaled proxy, Redis/Prometheus bonus.
- `.github/workflows/`: CI, GHCR, Pages, rollback.
- `RUNBOOK.md`: ordered commands and screenshot checklist.

Use Linux/WSL2 (the main queue uses `fcntl.flock`) and Docker Compose v2 or newer. Do not publish the leaky demonstration image. The included `secret.txt` is the instructor's deliberately fake value. Keep actual tokens and `.env` out of Git.

Local verification in the preparation environment: original tests 12 failed, 1 passed; completed tests 13 passed; local three-process queue experiment confirmed loss before locking and correct results after. Docker/GitHub/Redis/Prometheus runtime verification must still be carried out on the student's machine. See report.
