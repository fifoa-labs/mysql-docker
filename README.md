# FIFOA Labs MySQL images

Version-pinned MySQL 8.4.13 and 9.7.4 for linux/amd64 and linux/arm64. Application Compose uses `ghcr.io/fifoa-labs/mysql:<patch>`. The official MySQL entrypoint, MYSQL_* configuration, /var/lib/mysql data mount and writable /backups mount are preserved.

## Application commands

    docker compose exec database backup
    docker compose exec database backups --json
    docker compose exec database restore <archive.sql.gz>
    docker compose exec database remove-old-backups --keep 5

Plain backup and backup --modern produce the same managed gzip SQL and .sql.gz.json companion used by the updated personal image. Keep both original filenames. The archive includes one application schema, views, routines, triggers and events. An explicit backup --legacy writes historical single-file output.

## Build and verify locally

    make matrix
    make check
    make pre-push
    make build-mysql-9
    make test-mysql-9
    make test-mysql-interop-9

Repeat the final three targets with suffix 8 for MySQL 8.4.13. Build loads a local development image. Interoperability tests pull the recorded legacy producer digest, recreate a disposable server using exactly the same volume and environment, and restore both old formats onto fresh storage. Tests use synthetic databases.

## Application adoption

After publication, replace only the image repository at the exact same patch (for example huydbui/mysql:9.7.4 to ghcr.io/fifoa-labs/mysql:9.7.4). Pull and recreate the database service using its existing configuration. A version upgrade is a separate operation. Existing grants persist. Fresh clusters can explicitly provision a reporting role with insights-grant-readonly. Scheduled jobs that copy or rename a single archive should preserve the original managed pair or select backup --legacy.

See [operations](docs/OPERATIONS.md), [compatibility](docs/COMPATIBILITY.md), [release](docs/RELEASING.md), and [validation](docs/VALIDATION.md).
