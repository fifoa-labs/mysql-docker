# Review, validation and publication

## Required gates

1. Review code and documentation on a feature branch; merge only after passing tests.
2. Run `make check`, `make pre-push`, then build and test every supported version on each supported architecture.
3. Prove real recovery of existing unmanifested archives and managed archives into disposable database instances, including representative permissions, stored routines, collations, empty DBs, and failure paths.
4. Record base image digests, image scan/security results and the exact tested image digests. Document known gaps rather than treating mocked tests as runtime evidence.
5. Review official upstream version support, base-image patch pins and AMD64/ARM64 manifests.
6. Obtain maintainer's explicit approval before any registry publication or application deployment.

## Explicit publishing only

```bash
make publish-mysql-8
make publish
```

Publication commands require clean local `main` matching the GitHub `origin/main` server ref. They publish the patch, minor and major aliases under ghcr.io/fifoa-labs/mysql. The default major also receives latest. Authenticate with docker login ghcr.io using a package-write credential. Capture the published index and both child digests, verify package access on consuming machines, and validate the published artifacts independently.
