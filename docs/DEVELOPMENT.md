# Development

Use Python 3.11+, Git, Make, Docker Buildx and Docker Compose v2. No Python pip packages are required.

```bash
make matrix
make check
make pre-push
make build-mysql-8
make test-mysql-8
```

`make check` parses the version matrix, checks Python compilation and runs the standard-library unit test suite. `pre-push` additionally checks staged/unstaged whitespace patches and validates example Compose configuration using `.env.example`; it requires Docker CLI but not a running database.

`make build-mysql-8` creates a local `ghcr.io/fifoa-labs/mysql:<version>-dev` image; it never pushes. `make test-mysql-8` starts a database from that image with separate randomly named data and backup volumes, seeds a disposable database, tests native backup/restore, rejects corruption and verifies the database remains intact after rejected recovery. It removes only its own container and volumes. Docker must be running.

Record exactly which versions and CPU architectures were tested, the image SHA/digest and whether post-publish tests were performed. Unit tests are not evidence of a working image. Never run the older app-database smoke test, use an app Compose volume in tests, or publish during iteration.

## Git branch safeguards

`make pre-push` validates committed changes against the known local GitHub main ref (or local origin/main fallback), staged changes and unstaged changes; it refuses main/detached checkouts and unresolved merges. It does not fetch, stage, build, push or edit files. Fetch the desired GitHub main ref explicitly if stale.
