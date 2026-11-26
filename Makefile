# Local builds, disposable recovery tests and explicit GHCR publication.
PYTHON ?= python3
PLATFORM ?=
.PHONY: help matrix check pre-push build publish build-mysql-8 test-mysql-8 publish-mysql-8 build-mysql-9 test-mysql-9 publish-mysql-9
help:
	@echo "check / pre-push / matrix / build-mysql-<major> / test-mysql-<major> / publish-mysql-<major> / publish"
matrix:
	@$(PYTHON) tools/images.py matrix
check:
	@$(PYTHON) tools/check.py
pre-push:
	@$(PYTHON) tools/pre_push.py
	@$(MAKE) check
	@DB_ENV_FILE=.env.example docker compose --env-file .env.example -f docker-compose.local.yml config --quiet
build: build-mysql-8 build-mysql-9
publish:
	@$(PYTHON) tools/images.py publish
build-mysql-8:
	@$(PYTHON) tools/images.py build --major 8
test-mysql-8:
	@$(PYTHON) tools/integration.py --major 8
publish-mysql-8:
	@$(PYTHON) tools/images.py publish --major 8
build-mysql-9:
	@$(PYTHON) tools/images.py build --major 9
test-mysql-9:
	@$(PYTHON) tools/integration.py --major 9
publish-mysql-9:
	@$(PYTHON) tools/images.py publish --major 9

.PHONY: tree
tree:
	@find "$(if $(folder),$(folder),.)" -type f -not -path '*/.git/*' -not -name '*.pyc' | sort

.PHONY: test-mysql-interop-8 test-mysql-interop-9
test-mysql-interop-8 test-mysql-interop-9:
	@$(PYTHON) tools/interop.py --major $(lastword $(subst -, ,$@))

.PHONY: scan-mysql-8 scan-mysql-9
scan-mysql-8 scan-mysql-9:
	@$(PYTHON) tools/images.py scan --major $(lastword $(subst -, ,$@))
