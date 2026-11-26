# Operations — backup, restore and retention

## Credentials and storage

Set `MYSQL_DATABASE`, `MYSQL_USER`, and `MYSQL_PASSWORD` (or `MYSQL_ROOT_PASSWORD` for root) for native database commands. Host/port can be overridden with engine-prefixed variables. `BACKUP_DIR` defaults to `/backups`; `BACKUP_FILE_PREFIX` defaults to `backup`. Keep `/backups` on a persistent mount distinct from database data. Do not put secrets in Git, Docker build inputs, backup manifests or CLI arguments.

The engine writes a short-lived, 0600 client options file outside /backups. It uses native mysqldump/mysql clients; a configured application user needs adequate backup and restore privileges. Default fallback is the root password only when no explicit application password is configured.

## Creating backups

```bash
backup
backups
backups --json
```

The default and --modern write a managed pair. Select --legacy for single-file historical output. Legacy archives have no verifiable database identity or original server version. Dump consistency applies to transactional tables under no concurrent DDL; nontransactional engines, global users and replication state require separate safeguards.

## Destructive restore

Stop application workers and database clients, preserve a separate recovery copy, verify backup origin, then use:

```bash
restore <filename.sql.gz>                  # prompts for the exact database name
restore <filename.sql.gz> --yes --confirm-db <EXACT_DB>
restore <old-unmanifested.sql.gz> --legacy --legacy-confirm-db <EXACT_DB> --yes --confirm-db <EXACT_DB>
```

Restore refuses wrong managed engine/database, checksum mismatch, incompatible major versions, unsafe paths and missing/corrupt metadata. For legacy files, the operator must verify their original database/version independently. Successful preflight does **not** make the destructive import atomic: failures after dropping the destination can leave an incomplete or absent database.

## Scoped retention

```bash
remove-old-backups --keep 5             # dry-run
remove-old-backups --keep 5 --yes       # explicit deletion
```

Only completed, verifiably valid, database-scoped managed pairs are eligible. Legacy archives, unrelated files, directories, corrupt backups and symlinks are never deleted. `--keep 0` is prohibited. Back up important archives off-host before retention.

Application-schema backups skip server masking-policy definitions on clients that support them. If you use masking policies, manage those definitions separately. Both backup formats use the same dump options.
