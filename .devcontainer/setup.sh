#!/usr/bin/env bash
# Runs once when a Codespace is created: installs everything the project needs.
set -e

echo "== Python (coordinator, Participant B, CLI, log server)"
pip install -r phase2/python/requirements.txt

echo "== Node.js (Participant A)"
(cd phase2/nodejs && npm install)

echo "== Java (Participant C)"
(cd phase2/java && mvn -q -B package -DskipTests)

echo "== Coordinator address for the participants"
# The coordinator runs in the Codespace that joined Tailscale with the name "server".
# Every new terminal looks up its address, so participants never have to type it.
if ! grep -q "federated-learning-coordinator" ~/.bashrc 2>/dev/null; then
  cat >> ~/.bashrc <<'BASHRC'

# federated-learning-coordinator: find the Tailscale machine called "server"
if command -v tailscale >/dev/null 2>&1; then
  fl_server_ip="$(tailscale ip -4 server 2>/dev/null | head -n 1)"
  if [ -n "$fl_server_ip" ]; then
    export COORDINATOR_ADDRESS="$fl_server_ip:50051"
    echo "Federated learning: coordinator = $COORDINATOR_ADDRESS (Tailscale machine \"server\")"
  fi
fi
BASHRC
fi

echo
echo "Setup done. Next: connect this Codespace to Tailscale (see phase2/README.md):"
echo "    server Codespace:       sudo tailscale up --auth-key=\$TS_AUTH_KEY --hostname=server"
echo "    participant Codespace:  sudo tailscale up --auth-key=\$TS_AUTH_KEY --hostname=participant1"
