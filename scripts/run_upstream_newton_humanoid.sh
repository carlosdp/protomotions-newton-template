#!/usr/bin/env bash
set -euo pipefail

EXPECTED_ISAACLAB_COMMIT="e0d9f94116a8b0357ed1ddd3c52df6cf8b36fe51"

if [[ $# -ne 1 ]]; then
  echo "usage: $0 /path/to/IsaacLab" >&2
  exit 2
fi

ISAACLAB_ROOT="$(cd "$1" && pwd)"
UV_BIN="${UV_BIN:-uv}"
NUM_ENVS="${NUM_ENVS:-64}"
MAX_ITERATIONS="${MAX_ITERATIONS:-1}"
RUN_TIMEOUT_SECONDS="${RUN_TIMEOUT_SECONDS:-300}"

if [[ ! -f "${ISAACLAB_ROOT}/pyproject.toml" ]] ||
   [[ ! -f "${ISAACLAB_ROOT}/source/isaaclab_newton/setup.py" ]]; then
  echo "error: ${ISAACLAB_ROOT} is not an Isaac Lab 3 source checkout" >&2
  exit 2
fi

CURRENT_COMMIT="$(git -C "${ISAACLAB_ROOT}" rev-parse HEAD)"
if [[ "${CURRENT_COMMIT}" != "${EXPECTED_ISAACLAB_COMMIT}" ]] &&
   [[ "${ALLOW_UNTESTED_ISAACLAB:-0}" != "1" ]]; then
  echo "error: expected Isaac Lab beta 2 commit ${EXPECTED_ISAACLAB_COMMIT}" >&2
  echo "found: ${CURRENT_COMMIT}" >&2
  echo "set ALLOW_UNTESTED_ISAACLAB=1 to run a different revision" >&2
  exit 2
fi

cd "${ISAACLAB_ROOT}"

echo "Synchronizing the Isaac Lab 3 source environment..."
"${UV_BIN}" sync

if ! .venv/bin/python -c \
  'from pxr import Tf, Gf, Sdf, Usd, UsdGeom; print("OpenUSD", Usd.GetVersion())'
then
  echo "Repairing the usd-core/usd-exchange overlapping-file order..."
  "${UV_BIN}" pip install \
    --python .venv/bin/python \
    --reinstall \
    usd-core==25.11
  .venv/bin/python -c \
    'from pxr import Tf, Gf, Sdf, Usd, UsdGeom; print("OpenUSD", Usd.GetVersion())'
fi

echo "Running the closest valid headless Newton humanoid training proof..."
timeout \
  --signal=INT \
  --kill-after=20s \
  "${RUN_TIMEOUT_SECONDS}s" \
  "${UV_BIN}" run --no-sync train \
    --rl_library rsl_rl \
    --task Isaac-Humanoid-Direct-v0 \
    --num_envs "${NUM_ENVS}" \
    --max_iterations "${MAX_ITERATIONS}" \
    physics=newton_mjwarp
