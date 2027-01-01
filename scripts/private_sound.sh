#!/bin/bash
# Runs a command with a private sound server: one pretend speaker ("zspeaker") and one pretend
# microphone ("zmic"). No sound card is opened, so nothing is heard or recorded for real.
#   scripts/private_sound.sh COMMAND [arguments]
# The command gets PULSE_SERVER and PIPEWIRE_RUNTIME_DIR. Needs pipewire, pipewire-pulse, wireplumber.
set -u
dir=$(mktemp -d); mkdir -p "$dir/run" "$dir/config/pipewire/pipewire.conf.d" "$dir/config/wireplumber/wireplumber.conf.d" "$dir/state"; chmod 700 "$dir/run"
cat > "$dir/config/pipewire/pipewire.conf.d/devices.conf" <<C
context.objects = [
  { factory = adapter args = { factory.name = support.null-audio-sink node.name = zspeaker media.class = Audio/Sink audio.position = [ FL FR ] monitor.channel-volumes = true object.linger = true priority.session = 1000 } }
  { factory = adapter args = { factory.name = support.null-audio-sink node.name = zmic media.class = Audio/Source/Virtual audio.position = [ MONO ] object.linger = true priority.session = 3000 } }
]
C
cat > "$dir/config/wireplumber/wireplumber.conf.d/no-hardware.conf" <<C
wireplumber.profiles = { main = { hardware.audio = disabled, hardware.bluetooth = disabled, hardware.video-capture = disabled } }
C
inner() {
  export XDG_RUNTIME_DIR="$dir/run" PIPEWIRE_RUNTIME_DIR="$dir/run" XDG_CONFIG_HOME="$dir/config" XDG_STATE_HOME="$dir/state"
  pipewire >"$dir/pipewire.log" 2>&1 & a=$!
  for _ in $(seq 50); do [ -S "$dir/run/pipewire-0" ] && break; sleep 0.05; done
  wireplumber >"$dir/wireplumber.log" 2>&1 & b=$!
  pipewire-pulse >"$dir/pulse.log" 2>&1 & c=$!
  for _ in $(seq 100); do [ -S "$dir/run/pulse/native" ] && pw-cli ls Node 2>/dev/null | grep -q zmic && break; sleep 0.05; done
  sleep 0.7
  # The command itself gets its own places back; only the sound server is this one.
  PULSE_SERVER="unix:$dir/run/pulse/native" "$@"; code=$?
  kill $c $b $a 2>/dev/null; wait $c $b $a 2>/dev/null
  [ "${ZAZAP_SOUND_LOG:-}" ] && tail -n 20 "$dir"/*.log
  return $code
}
export dir; export -f inner
dbus-run-session --config-file="$(dirname "$0")/private_session.conf" -- bash -c 'inner "$@"' inner "$@"; code=$?
rm -rf "$dir"
exit $code
