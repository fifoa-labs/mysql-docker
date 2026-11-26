# Architecture — MySQL

## Boundaries

The user-facing application interface remains the familiar `backup`, `backups`, `restore`, `remove-old-backups`, plus explicit reporting-role tooling. The official upstream container owns DB initialization, data-dir layout, entrypoint and main daemon. This repository layers maintenance utilities and opt-in reporting SQL, not application schemas or server tuning.

`versions.json` maps reviewed major/version families to official upstream images and target platforms. `tools/images.py` drives local image creation and explicit publication; changing code does not change running containers.

## Backup format

Legacy unmanifested SQL/gzip files remain supported. `backup` (alias `backup --modern`) creates a new gzip SQL dump and publishes a JSON manifest after complete compression and gzip validation. The engine uses native dump and importer binaries, including routines, events and triggers.

Managed manifest includes `format`, `engine`, `database`, `archive`, `server_version`, `major`, `size`, `sha256`, and creation timestamp. It is **not** a signed attestation. Archive and manifest must travel together; if the manifest is missing, no checksum/source-identity guarantee exists.

## Safety and recovery

The code locks backup operations, validates filenames and regular-file types, never trusts symlinked backup files, preflights identity/integrity/version, and requires exact destructive confirmation. Retention skips incomplete/unrecognized/legacy material. SQL restore is not a transaction: after successful preflight, a failed replay can leave no usable target database. Operators must maintain separate recovery copies and stop application traffic.

The historical four-command interface is retained, but no unsafe `smoke-test -y` on the configured application database remains. Run host-side integration with unique containers and volumes only.

AMD64 and ARM64 are targeted; each version/platform combination still requires disposable runtime validation.
