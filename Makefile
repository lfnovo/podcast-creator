.PHONY: ruff lint test package-check tag

lint:
	uv run python -m mypy .

ruff:
	uv run ruff check . --fix

test:
	uv run pytest -v

package-check:
	uv run python scripts/package_check.py

tag:
	@version=$$(grep '^version = ' pyproject.toml | sed 's/version = "\(.*\)"/\1/'); \
	echo "Creating tag v$$version"; \
	git tag "v$$version"; \
	git push origin "v$$version"

