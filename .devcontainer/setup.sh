#!/usr/bin/env bash
# Runs once when a Codespace is created: installs everything the project needs.
set -e

echo "== Python (coordinator, Participant B, CLI, log server)"
pip install -r phase2/python/requirements.txt

echo "== Node.js (Participant A)"
(cd phase2/nodejs && npm install)

echo "== Java (Participant C)"
(cd phase2/java && mvn -q -B package -DskipTests)

echo
echo "Setup done. Next: connect this Codespace to Tailscale:"
echo "    sudo tailscale up --auth-key=\$TS_AUTH_KEY --hostname=<your-name>"
echo "Then see phase2/README.md, section 'Run with GitHub Codespaces'."
