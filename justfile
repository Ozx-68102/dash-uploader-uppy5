set dotenv-load := false

# Generate components and build the bundle
build:
    pnpm run build

# Build the webpack bundle
build-js:
    pnpm run build:js

# Generate the components
generate:
    pnpm run build:py

# Rebuild the bundle on change
watch:
    pnpm run watch

# Install Python and Node dependencies.
install:
    uv sync
    pnpm install

# Make git blame skip the formatting-only commits (run once per clone).
setup-git-blame:
    sh scripts/setup-git-blame.sh

# Point git hooks to .git-hooks (run once per clone).
setup-git-hooks:
    sh scripts/setup-git-hooks.sh

# Package the application for distribution (sdist and wheel).
package: clean build
    uv run python -m build

# Format TypeScript (oxfmt) and Python (ruff).
format:
    pnpm run format
    uv run ruff format

# Run Python unit tests.
test:
    uv run pytest

# Check formatting, lint, types and tests without writing changes.
check:
    pnpm run format:check
    pnpm run lint
    pnpm run typecheck
    uv run ruff format --check
    uv run ruff check
    uv run python devscripts/gen_upload_stub.py --check
    uv run pytest

# Publish the package to pypi using twine.
publish: package
    uv run twine upload dist/*

# Remove dist & build directories
clean:
    rm -rf dist
    rm -rf build
    rm -rf dash_uploader_uppy5/build
