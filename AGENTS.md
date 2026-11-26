# Maintaining FIFOA MySQL

Start with README.md and docs/OPERATIONS.md, COMPATIBILITY.md and RELEASING.md. Work on a feature branch. versions.json owns patch versions, official upstream index digests, interoperability fixture digests, platforms and the GHCR destination. Use one Dockerfile and the native MySQL clients. Preserve the upstream entrypoint, application credentials and both volume paths.

Preserve the managed format and explicit historical reader, verify backups before destructive restore, and maintain schema-scoped user support. Review migration and failure tests with any change to maintenance commands. Run make check, make pre-push, and disposable image/interop tests on both majors and architectures for a release. Scope cleanup to resources created by each test. Source tests, image tests and published digest checks each need their own evidence.

Build targets only load local candidates. Publishing is a separate maintainer operation from reviewed main. No CI publishing or application deployment. The PostgreSQL repository is the engineering reference.
