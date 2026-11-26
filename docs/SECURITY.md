# Security and safety review

This repository's security claims are limited to **source changes**, not a completed vulnerability assessment of published image digests.

- Never embed real passwords, secret files, SQL Server credentials or application dumps in Git or Docker context.
- MySQL CLI credentials are stored in a temporary mode-0600 options file and deleted after each operation.
- The database name and filesystem path are validated/escaped. Only trusted backups should be restored; archive integrity is not proof the SQL inside is safe.
- Complete managed archives have manifests, file size, SHA-256 and source identity. A manifest is not cryptographically signed. Legacy restore requires a separate conscious override.
- Restore is protected by exact database confirmation and a full native integrity preflight. Failures after replacement begins may leave an unusable database.
- Retention uses exclusive locks and only deletes managed pairs scoped to the current database. Symlinks, incomplete files and unrelated paths are ignored.
- Container integration creates separate data and backup volumes. No application services, production disks, or broad pruning are touched.
- Publish and deployment must be independently authorized; no CI workflow has registry push credentials.
- Check image baselines and installed OS/Python dependencies for vulnerabilities on each tested architecture and record actual findings before release.
AMD64 and ARM64 are targeted; each version/platform combination still requires disposable runtime validation.
