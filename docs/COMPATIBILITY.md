# Compatibility

Both producers use the same fifoa-legacy-managed-v1 manifest identifier, SHA-256 checksum and archive basename. A same-engine, same-major archive for the configured database can be restored with exact database confirmation. The image-only switch is tested at the exact patch with a cleanly stopped database and persistent data and backup volumes. Use test-mysql-interop-8 and test-mysql-interop-9 for the published personal producers.

An independently identified historical SQL gzip requires --legacy and --legacy-confirm-db in addition to normal destructive confirmation. A managed-looking filename with a missing companion is incomplete. A historical single-schema dump is replayed into the named database. SQL that includes USE statements retains its own database identifiers. Restore trusted files only, and never use renaming as database remapping.

For rollback preserve the original image digest and backup. After writes, reconcile data before reverting a volume snapshot. Major and cross-engine upgrades require their own migration.
