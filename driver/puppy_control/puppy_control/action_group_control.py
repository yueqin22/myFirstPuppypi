#!/usr/bin/env python3
# Action group runner for Puppy Pi / Hiwonder robots.
# Tries to use the vendor ActionGroupControl module to play *.d6a / *.d6ac files
# placed under the ActionGroups/ directory. Falls back to the old JSON stub if
# the vendor module is unavailable.

import json
import os
import sys
import threading
import time
from typing import Optional

# 尝试在常见路径中加入厂商 puppypi_control 目录，
# 该目录下包含官方的 action_group_control.py / puppy_kinematics.so 等。
_VENDOR_PATH_CANDIDATES = [
    "/home/ubuntu/software/puppypi_control",
    "/home/ubuntu/puppypi_control",
    "/home/ubuntu/ros2_ws/puppypi_control",
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "puppypi_control"),
]
for _p in _VENDOR_PATH_CANDIDATES:
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.append(_p)

try:
    # 官方桌面程序使用的小写模块名：action_group_control.py
    import action_group_control as AGC  # type: ignore
    _HAS_AGC = True
    print(f"[action_group_control] Using vendor module from: {AGC.__file__}")
except Exception as exc:  # pragma: no cover
    print(f"[action_group_control] Vendor action_group_control not available: {exc}")
    _HAS_AGC = False
    AGC = None  # type: ignore

# Global variable to store loaded action groups (JSON fallback)
action_groups = {}

# Candidate JSON paths for legacy stub
_JSON_PATHS = [
    os.path.join(os.path.dirname(__file__), "..", "action_groups.json"),
    os.path.join(os.path.dirname(__file__), "..", "..", "puppy_control", "action_groups.json"),
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "driver", "puppy_control", "action_groups.json"),
    "/home/ubuntu/ros2_ws/src/driver/puppy_control/action_groups.json",
    "./action_groups.json",
]


def load_action_groups():
    """Load JSON action groups for the fallback path."""
    global action_groups
    for path in _JSON_PATHS:
        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    action_groups = json.load(f)
                print(f"[action_group_control] Loaded JSON action groups from {path}")
                return True
            except Exception as e:  # pragma: no cover
                print(f"[action_group_control] Failed to load JSON from {path}: {e}")
    print("[action_group_control] Warning: No JSON action_groups file found, using empty dictionary")
    return False


def _run_with_agc(action_path: str, wait: bool) -> bool:
    """Run action using vendor AGC if available.

    对于官方 puppypi_control，AGC.runActionGroup(name, times) 会自己在
    /home/ubuntu/software/puppypi_control/ActionGroups 下查找 .d6a/.d6ac，
    所以这里只需按名称调用即可，不再手动拼接路径。
    action_path 参数目前仅用于兼容旧接口，可忽略其值。
    """
    if not _HAS_AGC:
        return False

    # 从路径推断动作名（去掉后缀）；当前实现里我们会直接传 name 进来。
    action_name = os.path.splitext(os.path.basename(action_path))[0]

    def _run():
        try:
            # 官方 action_group_control.runActionGroup(name, times=1)
            if hasattr(AGC, "runActionGroup"):
                AGC.runActionGroup(action_name, 1)
            else:
                print("[action_group_control] Vendor module missing runActionGroup()")
        except Exception as exc:  # pragma: no cover
            print(f"[action_group_control] AGC runActionGroup error: {exc}")

    if wait:
        _run()
    else:
        threading.Thread(target=_run, daemon=True).start()
    return True


def runActionGroup(name: str, wait: bool = False) -> bool:
    """
    Run an action group by name.
    Priority:
      1) Use vendor action_group_control with .d6a/.d6ac files in ActionGroups/.
      2) Fallback to JSON stub (prints only).
    """
    # 1) Try AGC with binary action files.
    # 对于官方库，我们直接把 name 传进去，让其自己解析 .d6a/.d6ac。
    if _HAS_AGC:
        print(f"[action_group_control] Requesting vendor action: {name} (wait={wait})")
        if _run_with_agc(name, wait):
            return True
        else:
            print("[action_group_control] Vendor AGC call failed, falling back to JSON stub")

    # 2) JSON fallback (no real motion; keeps API compatible)
    global action_groups
    if not action_groups:
        load_action_groups()

    if name in action_groups:
        action = action_groups[name]
        print(f"[action_group_control] (stub) Running action group: {name}")
        print(f"[action_group_control] Description: {action.get('description', 'No description')}")
        duration = action.get("duration", 1000)
        print(f"[action_group_control] Duration: {duration}ms")
        if wait:
            time.sleep(duration / 1000.0)
        return True

    print(f"[action_group_control] Error: Action group '{name}' not found (file or JSON)")
    return False


def stopActionGroup() -> bool:
    """Stop current action group if AGC supports it."""
    if _HAS_AGC and hasattr(AGC, "stopActionGroup"):
        try:
            AGC.stopActionGroup()
            print("[action_group_control] Stopped action group via AGC")
            return True
        except Exception as exc:  # pragma: no cover
            print(f"[action_group_control] stopActionGroup error: {exc}")
    print("[action_group_control] stopActionGroup called (stub)")
    return True


# Preload JSON to keep previous behaviour if AGC is absent.
load_action_groups()