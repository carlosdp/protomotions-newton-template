# ProtoMotions standalone Newton UV template

This is a ready-to-use downstream [uv](https://docs.astral.sh/uv/) project for
training ProtoMotions' SMPL MLP mimic policy with ProtoMotions' standalone
`--simulator newton` backend.

> [!NOTE]
> The repository name is historical and potentially misleading. This project
> does **not** use Isaac Lab, Isaac Sim, Omniverse Kit, or Isaac Lab 3's
> `newton_mjwarp` backend. It uses the independent Newton integration already
> implemented in ProtoMotions.

No ProtoMotions source is copied into this repository. The project installs
ProtoMotions from
[`carlosdp/ProtoMotions`](https://github.com/carlosdp/ProtoMotions/tree/codex/protomotions-pypi-uv-packaging)
and owns only its downstream experiment configuration.

## Included stack

- ProtoMotions 3.1 from `codex/protomotions-pypi-uv-packaging`
- ProtoMotions' `newton` extra
- NVIDIA Newton 1.0 and MuJoCo 3.5
- PyTorch 2.7.0 from the CUDA 12.8 wheel index
- Python 3.11 on Linux x86_64

Newton is GPU accelerated but does not launch Isaac Sim or Kit. A compute-only
NVIDIA container is sufficient; Vulkan, the NVIDIA `graphics` container
capability, and Isaac Sim EULA acceptance are not required.

## Prerequisites

- Linux x86_64
- Python 3.11
- an NVIDIA GPU and driver compatible with the CUDA 12.8 PyTorch wheels
- [uv](https://docs.astral.sh/uv/getting-started/installation/) 0.11.32 or newer
- Git and [Git LFS](https://git-lfs.com/)
- a ProtoMotions MotionLib `.pt` file prepared from AMASS

The ProtoMotions Git dependency uses Git LFS so its packaged SMPL MJCF and mesh
assets are materialized rather than installed as pointer files.

## Install

```bash
git lfs install
git clone https://github.com/carlosdp/protomotions-isaaclab-newton-template.git
cd protomotions-isaaclab-newton-template
uv sync --locked
```

No ProtoMotions checkout or Isaac Lab installation is required.

ProtoMotions currently pins `openmesh==1.2.1`, whose source archive predates
CMake 4. The project sets `CMAKE_POLICY_VERSION_MINIMUM=3.5` only for the
isolated OpenMesh build through uv's package-specific build variables. No
global CMake or shell configuration is changed.

## Prepare AMASS

Follow ProtoMotions'
[AMASS preparation guide](https://protomotions.github.io/getting_started/amass_preparation.html)
to create a MotionLib `.pt` file. Keep datasets and generated motion files
outside this repository and pass an absolute path at runtime.

The downstream experiment in
[`experiments/smpl_amass_mlp.py`](experiments/smpl_amass_mlp.py) matches the
flat-terrain environment, observations, rewards, termination, evaluator,
six-layer actor, and four-layer critic used by ProtoMotions'
`examples/experiments/mimic/mlp.py`. All framework and simulator code comes
from the installed distribution.

## Train

The upstream-scale four-GPU command is:

```bash
uv run protomotions train \
  --robot-name smpl \
  --simulator newton \
  --experiment-path experiments/smpl_amass_mlp.py \
  --experiment-name smpl_amass_newton_mlp \
  --motion-file /absolute/path/to/amass_train.pt \
  --num-envs 8192 \
  --batch-size 8192 \
  --ngpu 4 \
  --headless true
```

Results, checkpoints, and resolved configurations are written beneath
`results/smpl_amass_newton_mlp/`.

For a bounded single-GPU startup check:

```bash
timeout --signal=INT --kill-after=20s 300s \
  uv run protomotions train \
    --robot-name smpl \
    --simulator newton \
    --experiment-path experiments/smpl_amass_mlp.py \
    --experiment-name smpl_amass_newton_smoke \
    --motion-file /absolute/path/to/amass_train.pt \
    --num-envs 64 \
    --batch-size 64 \
    --ngpu 1 \
    --headless true \
    --training-max-steps 2048
```

ProtoMotions collects 32 environment steps per PPO epoch, so
`64 environments × 32 steps = 2048` executes exactly one rollout and
optimization epoch. Values below that are rounded down to zero epochs. The
timeout bounds simulator compilation, environment construction, rollout, and
optimization. Remove it and choose production-scale values only after this
smoke run completes.

## Validate

Run the package, CUDA, Newton, and bundled-asset preflight:

```bash
uv run python scripts/check_install.py
uv run protomotions info --json
uv run protomotions train --help
uv run python -m py_compile experiments/smpl_amass_mlp.py
uv pip check
```

To verify downstream configuration composition without starting the simulator:

```bash
uv run protomotions train \
  --robot-name smpl \
  --simulator newton \
  --experiment-path experiments/smpl_amass_mlp.py \
  --experiment-name smpl_amass_newton_config_check \
  --motion-file /absolute/path/to/amass_train.pt \
  --num-envs 64 \
  --batch-size 64 \
  --ngpu 1 \
  --headless true \
  --create-config-only
```

## Updating

Review the ProtoMotions branch and simulator dependency changes before
refreshing this Linux lock:

```bash
uv lock --upgrade
uv sync --locked
uv pip check
```

Commit `uv.lock` whenever the tested package set changes.
