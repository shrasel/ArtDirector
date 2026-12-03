#!/usr/bin/env bash
# Launch Craft desktop apps cleanly on macOS with --control port & token for --bridge MCP mode.
# Usage:
#   CRAFT_CONTROL_TOKEN="your-secret-token" ./scripts/open_craft_live.sh filmcraft
#   CRAFT_CONTROL_TOKEN="your-secret-token" ./scripts/open_craft_live.sh all

set -euo pipefail

TOKEN="${CRAFT_CONTROL_TOKEN:-}"
FILMCRAFT_TOKEN="${FILMCRAFT_CONTROL_TOKEN:-$TOKEN}"
MEDIA_ROOT="${STUDIO_ROOT:-${PWD}/studio}"
SCRATCH_ROOT="${SCRATCH_ROOT:-${HOME}/.gemini/antigravity/scratch}"

if [ -z "$TOKEN" ]; then
  echo "WARNING: CRAFT_CONTROL_TOKEN is not set. Set it in your environment or .env before launching live MCP apps." >&2
fi

launch_one() {
  case "$1" in
    photocraft)
      open -n -a "/Applications/PhotoCraft.app" \
        --env "PHOTOCRAFT_CONTROL_TOKEN=$TOKEN" \
        --args --control 7878 \
        --automation-read-root "$MEDIA_ROOT" \
        --automation-read-root "$SCRATCH_ROOT" \
        --automation-write-root "$MEDIA_ROOT"
      echo "Launched PhotoCraft live on 127.0.0.1:7878"
      ;;
    vectorcraft)
      open -n -a "/Applications/VectorCraft.app" \
        --env "VECTORCRAFT_CONTROL_TOKEN=$TOKEN" \
        --args --control 7979 \
        --automation-read-root "$MEDIA_ROOT" \
        --automation-read-root "$SCRATCH_ROOT" \
        --automation-write-root "$MEDIA_ROOT" \
        --automation-write-root "$SCRATCH_ROOT"
      echo "Launched VectorCraft live on 127.0.0.1:7979"
      ;;
    soundcraft)
      open -n -a "/Applications/SoundCraft.app" \
        --args --control 9875
      echo "Launched SoundCraft live on 127.0.0.1:9875"
      ;;
    filmcraft)
      pkill -x FilmCraft 2>/dev/null || true
      sleep 0.4
      open -n -a "/Applications/FilmCraft.app" \
        --env "FILMCRAFT_CONTROL_TOKEN=$FILMCRAFT_TOKEN" \
        --args --control 9876
      echo "Launched FilmCraft live on 127.0.0.1:9876"
      ;;
    effectcraft)
      open -n -a "/Applications/EffectCraft.app" \
        --args --control 9877
      echo "Launched EffectCraft live on 127.0.0.1:9877"
      ;;
    anicraft)
      open -n -a "/Applications/AniCraft.app" \
        --args --control 9878
      echo "Launched AniCraft live on 127.0.0.1:9878"
      ;;
    *)
      echo "Unknown app: $1 (choose: photocraft|vectorcraft|soundcraft|filmcraft|effectcraft|anicraft|all)" >&2
      exit 1
      ;;
  esac
}

target="${1:-all}"
if [ "$target" = "all" ]; then
  for app in photocraft vectorcraft soundcraft filmcraft effectcraft anicraft; do
    launch_one "$app"
  done
else
  for app in "$@"; do
    launch_one "$app"
  done
fi
