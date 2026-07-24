#!/usr/bin/env python3
"""Audit the current ProtoMotions and Isaac Lab 3 integration boundary."""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path
from typing import Any


PROTO_COMMIT = "96a0be05d6e4d88acb602614ed1b2bee5fb23ffb"
ISAACLAB_COMMIT = "e0d9f94116a8b0357ed1ddd3c52df6cf8b36fe51"


def read_text(root: Path, relative: str) -> str:
    path = root / relative
    if not path.is_file():
        raise FileNotFoundError(f"missing expected file: {path}")
    return path.read_text(encoding="utf-8")


def read_toml(root: Path, relative: str) -> dict[str, Any]:
    return tomllib.loads(read_text(root, relative))


def find_requirement(requirements: list[str], name: str) -> str | None:
    normalized = name.lower().replace("_", "-")
    for requirement in requirements:
        candidate = requirement.lower().replace("_", "-")
        if candidate.startswith(normalized):
            return requirement
    return None


def inspect_protomotions(root: Path) -> dict[str, Any]:
    project = read_toml(root, "pyproject.toml")["project"]
    dependencies = project["dependencies"]
    isaaclab_extra = project["optional-dependencies"]["isaaclab"]
    launcher_imports = read_text(root, "protomotions/utils/simulator_imports.py")
    train_agent = read_text(root, "protomotions/train_agent.py")
    simulator = read_text(root, "protomotions/simulator/isaaclab/simulator.py")

    checks = {
        "python_allows_3_12": project["requires-python"] == ">=3.8,<3.13",
        "torch_is_below_2_8": find_requirement(dependencies, "torch") == "torch>=2.2,<2.8",
        "extra_selects_isaaclab_2_3": any("isaaclab[all,isaacsim]==2.3.2.post1" in item for item in isaaclab_extra),
        "extra_is_python_3_11_only": any("python_version == '3.11'" in item for item in isaaclab_extra),
        "always_imports_app_launcher": "from isaaclab.app import AppLauncher" in launcher_imports,
        "always_constructs_app_launcher": "AppLauncher(" in train_agent,
        "imports_physx_cfg_from_isaaclab_sim": (
            "from isaaclab.sim import SimulationContext, PhysxCfg" in simulator
        ),
        "uses_isaaclab_2_physx_field": "physx=PhysxCfg(" in simulator,
    }
    return {
        "version": project["version"],
        "expected_commit": PROTO_COMMIT,
        "checks": checks,
    }


def inspect_isaaclab(root: Path) -> dict[str, Any]:
    project = read_toml(root, "pyproject.toml")["project"]
    dependencies = project["dependencies"]
    humanoid_cfg = read_text(
        root,
        "source/isaaclab_tasks/isaaclab_tasks/direct/humanoid/humanoid_env_cfg.py",
    )
    setup_py = read_text(root, "source/isaaclab/setup.py")

    checks = {
        "requires_python_3_12": project["requires-python"] == ">=3.12,<3.13",
        "pins_torch_2_10": find_requirement(dependencies, "torch") == "torch==2.10.0",
        "uses_local_newton_package": "isaaclab-newton[all]" in dependencies,
        "humanoid_has_newton_mjwarp": "newton_mjwarp: NewtonCfg" in humanoid_cfg,
        "uses_physics_field": "physics=HumanoidPhysicsCfg()" in humanoid_cfg,
        "declares_usd_core": "usd-core>=25.11,<26.0" in setup_py,
        "declares_usd_exchange": "usd-exchange>=2.2" in setup_py,
    }
    return {
        "expected_commit": ISAACLAB_COMMIT,
        "checks": checks,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify the known blocked ProtoMotions/Isaac Lab 3 compatibility boundary."
    )
    parser.add_argument("--protomotions-root", type=Path)
    parser.add_argument("--isaaclab-root", type=Path)
    parser.add_argument("--json", action="store_true", dest="as_json")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report: dict[str, Any] = {
        "status": "BLOCKED",
        "reason": (
            "ProtoMotions targets Isaac Lab 2.3/Python 3.11/Torch <2.8 and "
            "does not implement Isaac Lab 3's kit-less Newton interfaces."
        ),
    }

    try:
        if args.protomotions_root is not None:
            report["protomotions"] = inspect_protomotions(args.protomotions_root.resolve())
        if args.isaaclab_root is not None:
            report["isaaclab"] = inspect_isaaclab(args.isaaclab_root.resolve())
    except (FileNotFoundError, KeyError, tomllib.TOMLDecodeError) as error:
        print(f"audit error: {error}", file=sys.stderr)
        return 2

    failed_checks: list[str] = []
    for section_name in ("protomotions", "isaaclab"):
        section = report.get(section_name, {})
        for check_name, passed in section.get("checks", {}).items():
            if not passed:
                failed_checks.append(f"{section_name}.{check_name}")

    report["all_known_contracts_detected"] = not failed_checks
    report["failed_checks"] = failed_checks

    if args.as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"Compatibility status: {report['status']}")
        print(report["reason"])
        if args.protomotions_root is None or args.isaaclab_root is None:
            print("Pass both checkout roots to verify every source contract.")
        for section_name in ("protomotions", "isaaclab"):
            section = report.get(section_name)
            if section:
                print(f"\n{section_name}:")
                for check_name, passed in section["checks"].items():
                    print(f"  {'PASS' if passed else 'FAIL'}  {check_name}")
        print(
            "\nKnown blocked boundary verified."
            if not failed_checks
            else "\nOne or more source contracts changed; review before relying on this report."
        )

    return 0 if not failed_checks else 1


if __name__ == "__main__":
    raise SystemExit(main())
