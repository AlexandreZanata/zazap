#!/bin/bash
# Hears and records voice messages with the real app: scripts/check_sound.sh APP
# Private desktop session and private sound server with pretend devices; no sound is made.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
"$here/private_sound.sh" bash -c 'export ZAZAP_PRIVATE_PULSE="$PULSE_SERVER" ZAZAP_PRIVATE_DISPLAY="${ZAZAP_PRIVATE_DISPLAY:-:96}"; exec "$0/private_session.sh" "$1" --ephemeral --state chat:3 -- /usr/bin/python3 "$0/check_sound.py"' "$here" "$1"
