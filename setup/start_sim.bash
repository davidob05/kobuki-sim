#!/bin/bash

set -euo pipefail

if ! PYTHON_BIN="$(command -v python3)"; then
  echo "python3 executable not found in PATH" >&2
  exit 1
fi

export COLCON_TRACE="${COLCON_TRACE:-}"
export AMENT_TRACE_SETUP_FILES="${AMENT_TRACE_SETUP_FILES:-}"
export AMENT_PYTHON_EXECUTABLE="${AMENT_PYTHON_EXECUTABLE:-${PYTHON_BIN}}"
export COLCON_PYTHON_EXECUTABLE="${COLCON_PYTHON_EXECUTABLE:-${PYTHON_BIN}}"
export COLCON_PREFIX_PATH="${COLCON_PREFIX_PATH:-}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
WORLD_ID="${1:-1}"

# Generate worlds only if none exist.
WORLD_GEN_SCRIPT="${REPO_ROOT}/scripts/create_manual_tracks.py"
if [[ ! -f "${WORLD_GEN_SCRIPT}" ]]; then
  echo "World generator not found: ${WORLD_GEN_SCRIPT}" >&2
  exit 1
fi
if ! compgen -G "${REPO_ROOT}/worlds/track_*.world" > /dev/null; then
  "${PYTHON_BIN}" "${WORLD_GEN_SCRIPT}" --output-dir "${REPO_ROOT}/worlds"
fi

WORLD_PATH="${REPO_ROOT}/worlds/track_${WORLD_ID}.world"
if [[ ! -f "${WORLD_PATH}" ]]; then
  echo "World file not found: ${WORLD_PATH}" >&2
  exit 1
fi

cd "${REPO_ROOT}"
# Build the main sim package plus teammate deps if they exist.
BUILD_PATHS=(. "${REPO_ROOT}/kobuki_matthew_test_code")
if [[ -d "${REPO_ROOT}/ugrdv_kobuki_msgs" ]]; then
  BUILD_PATHS+=("${REPO_ROOT}/ugrdv_kobuki_msgs")
fi
colcon build --symlink-install --base-paths "${BUILD_PATHS[@]}"
source install/setup.bash

ros2 launch kobuki_team_b_code sim_playback.launch.py "world:=${WORLD_PATH}"
