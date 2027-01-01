#!/bin/bash
# Desktop integration check in a private session: scripts/check_desktop.sh APP
set -eu
here=$(cd "$(dirname "$0")" && pwd)
# The login manager is played on the same private bus.
exec_check='export DBUS_SYSTEM_BUS_ADDRESS="$DBUS_SESSION_BUS_ADDRESS"; exec /usr/bin/python3 "$0" "$@"'
"$here/private_session.sh" sleep 240 -- bash -c "$exec_check" "$here/check_desktop.py" "$1"
