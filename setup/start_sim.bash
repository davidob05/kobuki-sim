#!/bin/bash

set -euo pipefail

if ! PYTHON_BIN="$(command -v python3)"; then
  echo "python3 executable not found in PATH" >&2
  exit 1
fi

: "${COLCON_TRACE:=}"
: "${AMENT_TRACE_SETUP_FILES:=}"
: "${AMENT_PYTHON_EXECUTABLE:=${PYTHON_BIN}}"
: "${COLCON_PYTHON_EXECUTABLE:=${PYTHON_BIN}}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
WORLD_ID="${1:-1}"

WORLD_PATH="${REPO_ROOT}/worlds/track_${WORLD_ID}.world"
if [[ ! -f "${WORLD_PATH}" ]]; then
  echo "World file not found: ${WORLD_PATH}" >&2
  exit 1
fi

cd "${REPO_ROOT}"
colcon build --symlink-install
source install/setup.bash

ros2 launch kobuki_team_b_code sim_playback.launch.py "world:=${WORLD_PATH}"
