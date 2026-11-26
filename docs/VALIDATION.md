# Validation

Run make check for offline source tests. The pull-request workflow builds native linux/amd64 and linux/arm64 candidates for both version families. Read each job conclusion for the specific commit.

The recovery suite checks the SQL server version, stored objects, data, schema-user restores and corruption rejection. The interoperability drill uses published personal producer digests, authenticates with the same schema user after replacing only the image, and restores historical and managed backups into a fresh instance. Development-image results apply to the tested artifacts. Record published index and child digests, per-platform restore results and scan output for a release.
