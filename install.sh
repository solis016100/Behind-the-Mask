#!/usr/bin/env sh
set -eu

# EDEN-safe: operates only inside this extracted project, does not use sudo,
# apt, Docker, systemd, Caddy/Apache, /srv, or any existing EDEN directory.
PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$PROJECT_DIR"
python3 -m venv .venv
. .venv/bin/activate
python -m unittest discover -s tests -v
printf '\nInstalled locally in %s\n' "$PROJECT_DIR"
printf 'Start with: .venv/bin/python -m btm.server --host 127.0.0.1 --port 8765\n'

