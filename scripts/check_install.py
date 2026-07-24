#!/usr/bin/env python3
"""Validate the installed standalone ProtoMotions Newton environment."""

from __future__ import annotations

import importlib.metadata
import platform
import sys

import torch
import warp as wp

import newton
import protomotions
from protomotions.assets import asset_path


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FAIL: {message}")


def main() -> None:
    require(sys.platform == "linux", f"expected Linux, detected {sys.platform}")
    require(
        platform.machine() == "x86_64",
        f"expected x86_64, detected {platform.machine()}",
    )
    require(torch.cuda.is_available(), "PyTorch cannot access a CUDA GPU")

    wp.init()
    device = wp.get_device()
    require(device.is_cuda, f"Warp selected a non-CUDA device: {device}")

    smpl_mjcf = asset_path("mjcf", "smpl_humanoid.xml")
    require(smpl_mjcf.is_file(), f"missing packaged SMPL MJCF: {smpl_mjcf}")

    print(f"ProtoMotions: {protomotions.__version__}")
    print(f"Newton: {importlib.metadata.version('newton')}")
    print(f"MuJoCo: {importlib.metadata.version('mujoco')}")
    print(f"PyTorch: {torch.__version__}")
    print(f"CUDA device: {torch.cuda.get_device_name(0)}")
    print(f"Warp device: {device}")
    print(f"SMPL MJCF: {smpl_mjcf}")
    print("Standalone Newton preflight passed.")


if __name__ == "__main__":
    main()
