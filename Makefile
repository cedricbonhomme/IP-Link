# Tasks of the maintainers. Run `make` to list them.

REMOTES = origin github codefloe
DOCS_REMOTE = origin
GITHUB_REPO = cedricbonhomme/IP-Link

VERSION := $(shell sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)
TAG = v$(VERSION)
# The section of this version in NEWS.md, without its title.
NOTES = awk -v title="\#\#\# $(VERSION) " '/^\#\#\# / { found = index($$0, title) == 1; next } found' NEWS.md

.DEFAULT_GOAL := help
.PHONY: help install test lint push docs notes check-release release

help: ## List the tasks
	@awk -F ':.*## ' '/^[a-z-]+:.*## / { printf "  %-10s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

install: ## Install the project and the pre-commit hooks
	poetry install
	poetry run pre-commit install

test: ## Run the tests
	poetry run pytest

lint: ## Run the pre-commit hooks on all the files
	poetry run pre-commit run --all-files

push: ## Push master to all the remotes
	@set -e; for remote in $(REMOTES); do git push $$remote master; done

docs: ## Publish docs/ on man.sr.ht
	@test "$$(git branch --show-current)" = master || { echo "Not on master."; exit 1; }
	@test -z "$$(git status --porcelain docs)" || { echo "Commit the changes of docs/ first."; exit 1; }
	git subtree push --quiet --prefix=docs $(DOCS_REMOTE) wiki

notes: ## Show the release notes of the current version
	@$(NOTES)

check-release:
	@test "$$(git branch --show-current)" = master || { echo "Not on master."; exit 1; }
	@test -z "$$(git status --porcelain)" || { echo "Commit or remove the local changes first."; exit 1; }
	@test -n "$$($(NOTES))" || { echo "No section for $(VERSION) in NEWS.md."; exit 1; }
	@! git rev-parse --quiet --verify refs/tags/$(TAG) > /dev/null || { echo "$(TAG) already exists: change the version in pyproject.toml."; exit 1; }

release: check-release test lint ## Tag the current version, then publish it on GitHub and PyPI
	@$(NOTES)
	@printf 'Publish $(TAG) on PyPI? This cannot be undone. [y/N] '; read answer; test "$$answer" = y
	git tag -s $(TAG) -m "IP-Link $(VERSION)"
	@set -e; for remote in $(REMOTES); do git push --atomic $$remote master $(TAG); done
	$(NOTES) | gh release create $(TAG) -R $(GITHUB_REPO) --verify-tag --title "Release $(VERSION)" --notes-file -
