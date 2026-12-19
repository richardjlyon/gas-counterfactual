#!/bin/sh
# The standard test run for model-gas-counterfactual: the same on VM 113 and the Mac Mini.
# Sets up the pinned environment (uv.lock), then runs the tests given (default: the whole suite).
# Every test must pass: there are no "known failures". The whole suite is heavy (about 2 hours,
# about 2 GiB, single process), so run it on the Mac Mini; one file at a time is fine on VM 113.
set -eu
cd "$(dirname "$0")/.."
uv sync --frozen --quiet
exec uv run --frozen pytest -q "$@"
