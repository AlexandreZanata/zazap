#!/bin/bash
# Runs the app in a private X server and a private message bus, then a check against it.
#   scripts/private_session.sh APP [app arguments] -- COMMAND [arguments]
# Nothing touches the desktop in use: no window, notification, sound or tray icon of the user's.
# Home, settings, runtime directory and sound server are private too. Turning a screen reader on
# writes a desktop setting, and without the in-memory settings that reached the real account.
set -u
private=$(mktemp -d); mkdir -p "$private/home" "$private/run"; chmod 700 "$private/run"
[ "${ZAZAP_PRIVATE_HOME:-}" ] || { export HOME="$private/home"; export XDG_CONFIG_HOME="$HOME/config" XDG_CACHE_HOME="$HOME/cache" XDG_DATA_HOME="$HOME/data" XDG_STATE_HOME="$HOME/state"; }
export XDG_RUNTIME_DIR="$private/run" GSETTINGS_BACKEND=memory PULSE_SERVER="${ZAZAP_PRIVATE_PULSE:-unix:/nonexistent}"
export LANG=${ZAZAP_PRIVATE_LANG:-pt_BR.UTF-8}; unset LC_ALL LC_MESSAGES LANGUAGE DBUS_SESSION_BUS_ADDRESS DCONF_PROFILE
mkdir -p "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME"
app=(); while [ $# -gt 0 ] && [ "$1" != "--" ]; do app+=("$1"); shift; done; shift
export ZAZAP_PRIVATE_LOG=${ZAZAP_PRIVATE_LOG:-/dev/null}
display=${ZAZAP_PRIVATE_DISPLAY:-:97}
Xvfb "$display" -screen 0 1600x1000x24 -nolisten tcp >/dev/null 2>&1 & x=$!
trap 'kill $x 2>/dev/null; wait $x 2>/dev/null; rm -rf "$private"' EXIT
for _ in $(seq 50); do [ -S "/tmp/.X11-unix/X${display#:}" ] && break; sleep 0.1; done
run() {
  if [ "${ZAZAP_READER:-1}" = 1 ]; then
    /usr/libexec/at-spi-bus-launcher --launch-immediately >/dev/null 2>&1 & launcher=$!
    for _ in $(seq 50); do busctl --user status org.a11y.Bus >/dev/null 2>&1 && break; sleep 0.1; done
    /usr/libexec/at-spi2-registryd >/dev/null 2>&1 & registry=$!
    sleep 0.5
    busctl --user set-property org.a11y.Bus /org/a11y/bus org.a11y.Status IsEnabled b true
    busctl --user set-property org.a11y.Bus /org/a11y/bus org.a11y.Status ScreenReaderEnabled b true
  fi
  local n=$1; shift
  "${@:1:$n}" >"$ZAZAP_PRIVATE_LOG" 2>&1 & app=$!
  export ZAZAP_APP_PID=$app
  shift "$n"
  "$@"; code=$?
  kill "$app" ${registry:-} ${launcher:-} 2>/dev/null
  return $code
}
export -f run
env -u WAYLAND_DISPLAY DISPLAY="$display" XDG_SESSION_TYPE=x11 dbus-run-session --config-file="$(dirname "$0")/private_session.conf" -- bash -c 'run "$@"' run "${#app[@]}" "${app[@]}" "$@"
