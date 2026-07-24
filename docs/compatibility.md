# Compatibility evidence and migration boundary

This document records the exact boundary tested for the proposed downstream
ProtoMotions + Isaac Lab 3 Newton integration.

## Versions inspected

- ProtoMotions packaging branch:
  `carlosdp/ProtoMotions@96a0be05d6e4d88acb602614ed1b2bee5fb23ffb`
- Isaac Lab:
  `release/3.0.0-beta2@e0d9f94116a8b0357ed1ddd3c52df6cf8b36fe51`
- Isaac Lab root environment: Python 3.12, Torch 2.10.0 + CUDA 12.8
- Remote proof: Linux x86_64, RTX 4090, NVIDIA driver 580.126.09,
  `NVIDIA_DRIVER_CAPABILITIES=compute,utility`

The ProtoMotions repository and its existing Isaac Lab 2 downstream template
were not changed as part of this work.

## Package-resolution incompatibility

ProtoMotions 3.1.0 declares:

```text
requires-python = >=3.8,<3.13
torch = >=2.2,<2.8
isaaclab extra = isaaclab[all,isaacsim]==2.3.2.post1 on Python 3.11
isaaclab extra = torch==2.7.0 on Python 3.11 Linux x86_64
```

Isaac Lab 3 beta 2's source project declares:

```text
requires-python = >=3.12,<3.13
torch = 2.10.0
torchvision = 0.25.0
torchaudio = 2.10.0
```

An isolated uv resolution with ProtoMotions and `torch==2.10.0` fails:

```text
Because only protomotions==3.1.0 is available and
protomotions==3.1.0 depends on torch>=2.2,<2.8 ...
your project's requirements are unsatisfiable.
```

This failure occurs before a simulator is imported. Extra indexes, CUDA driver
changes, or Vulkan libraries cannot resolve it.

## Distribution boundary

As inspected on 2026-07-24:

- the public `isaaclab` index exposes the 2.3 line, not the Isaac Lab 3 Newton
  package set;
- `isaaclab-newton` is not available from the public Python package index;
- Isaac Lab 3's official uv workflow resolves `isaaclab`, `isaaclab-newton`,
  `isaaclab-physx`, `isaaclab-rl`, `isaaclab-tasks`, and related packages as
  local paths within an Isaac Lab source checkout.

Therefore a standalone downstream `pyproject.toml` cannot truthfully express
the full Isaac Lab 3 Newton environment using published requirements today.

## Runtime API incompatibility

The package conflict is not the only blocker.

### Launch boundary

When `--simulator isaaclab` is selected, ProtoMotions imports
`isaaclab.app.AppLauncher`, creates the app, and passes `simulation_app` into
its simulator. Isaac Lab 3 selects the kit-less Newton path from a physics
preset and does not require an Isaac Sim app.

### Physics configuration

ProtoMotions imports `PhysxCfg` from `isaaclab.sim` and constructs
`SimulationCfg(..., physx=PhysxCfg(...))`. Isaac Lab 3 moved backend-specific
physics configuration out of that interface. The validated humanoid task uses:

```python
from isaaclab_newton.physics import MJWarpSolverCfg, NewtonCfg

SimulationCfg(
    physics=NewtonCfg(solver_cfg=MJWarpSolverCfg(...)),
)
```

The command-line selector is `physics=newton_mjwarp`.

### Runtime data

ProtoMotions' Isaac Lab adapter reads and writes articulation, rigid-body,
contact, and reset data as Torch tensors through the Isaac Lab 2 data model.
Isaac Lab 3's multi-backend interface uses Warp-backed proxy arrays and
explicit Torch views. These paths need a semantic migration, not import aliases.

## Closest-valid runtime proof

The upstream `Isaac-Humanoid-Direct-v0` task has an explicit
`newton_mjwarp` preset. The bounded proof:

```bash
uv run --no-sync train \
  --rl_library rsl_rl \
  --task Isaac-Humanoid-Direct-v0 \
  --num_envs 64 \
  --max_iterations 1 \
  physics=newton_mjwarp
```

completed:

- kit-less startup with compute/utility driver capabilities only;
- 64 CUDA environments;
- MJWarp solver initialization and CUDA graph capture;
- actor MLP `75 -> 400 -> 200 -> 100 -> 21`;
- critic MLP `75 -> 400 -> 200 -> 100 -> 1`;
- learning iteration 0, 2,048 steps, and a clean process exit.

This proves that the host and fully headless Isaac Lab 3 Newton stack are
viable. It does not prove ProtoMotions compatibility.

## Current OpenUSD installation-order issue

The beta 2 source resolution selected both `usd-core==25.11` and
`usd-exchange==2.3.0`. Both distributions own files under the same `pxr`
package. In the tested uv installation order, importing the environment mixed
USD 25.11 and 25.5 extension types and failed before simulation with duplicate
type-registration errors.

Reinstalling `usd-core==25.11` last inside the isolated environment restored a
consistent `pxr` tree:

```bash
uv pip install --python .venv/bin/python --reinstall usd-core==25.11
```

The wrapper applies this only if the OpenUSD import probe fails. This is an
upstream beta packaging workaround, not a ProtoMotions fix.

## Upstream references

- [Isaac Lab 3 kit-less installation](https://isaac-sim.github.io/IsaacLab/release/3.0.0-beta2/source/setup/installation/kitless_installation.html)
- [Newton installation](https://isaac-sim.github.io/IsaacLab/release/3.0.0-beta2/source/overview/core-concepts/physical-backends/newton/installation.html)
- [MJWarp solver](https://isaac-sim.github.io/IsaacLab/release/3.0.0-beta2/source/overview/core-concepts/physical-backends/newton/mjwarp-solver.html)
- [Experimental uv source workflow](https://isaac-sim.github.io/IsaacLab/release/3.0.0-beta2/source/setup/installation/uv_run.html)
- [Isaac Lab 3 migration guide](https://isaac-sim.github.io/IsaacLab/develop/source/migration/migrating_to_isaaclab_3-0.html)
