#!/bin/sh
# Run the integration tests (Home Assistant test harness) in Docker - also on
# Windows, where the pinned homeassistant package does not install.
#   sh scripts/test-docker.sh [pytest args]
# The pip cache lives in a Docker volume, so later runs start in seconds.
set -e
cd "$(dirname "$0")/.."
src="$(pwd)"
command -v cygpath >/dev/null 2>&1 && src="$(cygpath -w "$src")"
MSYS_NO_PATHCONV=1 docker run --rm -v "$src:/src:ro" -v meterproxy-pip-cache:/root/.cache/pip \
  python:3.13 sh -c '
  cp -r /src /w && cd /w && rm -rf .venv* .pytest_cache &&
  pip install -q --root-user-action=ignore --disable-pip-version-check -r requirements-test-ha.txt &&
  ruff check . &&
  python -m pytest -p no:cacheprovider "$@"' sh "$@"
