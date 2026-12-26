#!/usr/bin/env python3
"""Check the local environment for SimpleSensorSync quickly (read-only).

Usage:
    python3 check_env.py [--ip 192.168.1.188] [--strict]

Prints availability of build tools, Python packages, serial ports, network
reachability and the local ZeroMQ port. It never opens serial ports or sends
UDP packets; only optional ICMP ping. Exit code is 0 unless --strict and an
essential build/runtime item is missing.
"""
from __future__ import annotations

import argparse
import ctypes.util
import glob
import importlib.util
import platform
import shutil
import socket
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]


def run(cmd: list[str], timeout: float = 2.0) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or p.stderr).strip()
    except Exception as exc:
        return 127, str(exc)


def has_python_pkg(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


def python_has_pkg(python: str, name: str) -> bool:
    code = (
        "import importlib.util, sys; "
        f"sys.exit(0 if importlib.util.find_spec({name!r}) else 1)"
    )
    rc, _ = run([python, "-c", code], timeout=5.0)
    return rc == 0


def port_open(host: str, port: int, timeout: float = 0.3) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def serial_ports() -> list[str]:
    try:
        from serial.tools import list_ports  # type: ignore
        return [p.device for p in list_ports.comports()]
    except Exception:
        return sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))


def ping(ip: str) -> tuple[bool, str]:
    if platform.system().lower().startswith("win"):
        cmd = ["ping", "-n", "1", "-w", "1000", ip]
    elif platform.system().lower() == "darwin":
        cmd = ["ping", "-c", "1", "-W", "1000", ip]
    else:
        cmd = ["ping", "-c", "1", "-W", "1", ip]
    rc, out = run(cmd, timeout=3.0)
    return rc == 0, out.splitlines()[-1] if out else ""


def main() -> int:
    ap = argparse.ArgumentParser(description="SimpleSensorSync 本机环境检查（只读）")
    ap.add_argument("--ip", default="192.168.1.188", help="要 ping 的板子 IP，默认 192.168.1.188")
    ap.add_argument("--strict", action="store_true", help="缺少核心项时返回非 0")
    args = ap.parse_args()

    problems: list[str] = []
    print(f"平台: {platform.platform()}")
    print(f"Python: {sys.version.split()[0]} ({sys.executable})")
    if sys.version_info < (3, 10):
        problems.append("Python < 3.10（Python SDK 要求 >= 3.10）")
    print(f"仓库根目录: {REPO}  ({'存在' if (REPO / 'python').is_dir() else '未找到 python/'})")

    print("\n[编译依赖]")
    for tool, pkg in (("cmake", "cmake"), ("c++", "g++ 或 clang++"), ("make", "make")):
        path = shutil.which(tool)
        print(f"  {pkg}: {path or '未找到'}")
        if tool == "cmake" and not path:
            problems.append("缺少 cmake")
    zmq_lib = ctypes.util.find_library("zmq")
    print(f"  libzmq (find_library): {zmq_lib or '未找到'}")
    if not zmq_lib:
        problems.append("缺少 libzmq3-dev（C++ SDK 编译需要）")
    rc, _ = run(["pkg-config", "--exists", "libzmq"])
    if shutil.which("pkg-config"):
        print(f"  pkg-config libzmq: {'有' if rc == 0 else '无或未安装 pkg-config'}")
    rc, ver = run(["pkg-config", "--modversion", "opencv4"])
    if ver:
        print(f"  OpenCV: {ver}")
    elif Path("/usr/include/opencv4").is_dir():
        print("  OpenCV: 头文件存在 (/usr/include/opencv4)")
    else:
        print("  OpenCV: 未检测到（仅影响 VideoCam 等示例）")
    for binary in (
        "build/example/NetCam/net_cam",
        "build/example/VideoCam/video_cam",
        "build/tools/monitor/monitor",
    ):
        print(f"  {binary}: {'已构建' if (REPO / binary).is_file() else '未构建'}")

    print("\n[Python 包]")
    uv_path = shutil.which("uv")
    print(f"  uv: {uv_path or '未找到（可用 venv + pip 代替）'}")
    venv_python = next(
        (
            p
            for p in (
                REPO / "python" / ".venv" / "bin" / "python",
                REPO / "python" / ".venv" / "Scripts" / "python.exe",
            )
            if p.is_file()
        ),
        None,
    )
    print(f"  python/.venv: {venv_python or '未找到'}")
    for module, label in (("serial", "pyserial"), ("zmq", "pyzmq"), ("numpy", "numpy")):
        ok = has_python_pkg(module)
        where = ""
        if not ok and venv_python is not None and python_has_pkg(str(venv_python), module):
            ok = True
            where = "（python/.venv）"
        print(f"  {label}: {'有' if ok else '没有'}{where}")
        if not ok:
            problems.append(f"当前 Python 缺少 {label}（在 python/ 下 uv sync，或 pip install pyserial pyzmq numpy）")

    print("\n[串口]")
    ports = serial_ports()
    print("  " + (", ".join(ports) if ports else "未发现 /dev/ttyACM* 或 /dev/ttyUSB*"))
    print("  提示：板子在线时用 board_config.py read 测试；确保用户有串口权限（dialout 组）。")

    print(f"\n[网络/板子 {args.ip}]")
    ok, last = ping(args.ip)
    print(f"  ping: {'通' if ok else '不通'}" + (f" — {last}" if last and not ok else ""))
    if not ok:
        print("  该网段可能未连接；USB 供电/串口方式不需要这一步。")
    in_use = port_open("127.0.0.1", 4565)
    print(f"  本地 ZeroMQ 4565: {'已被占用（可能已有 C++ SDK/Python 发布者在运行）' if in_use else '空闲'}")
    if in_use:
        print("  同一主机只能有一个发布进程 bind 4565；外部监听请 connect，不要启动第二个发布者。")

    print("\n[仓库内常用文件]")
    for p in (
        "firmware/FIRMWARE_2027_Preview.uf2",
        "firmware/SDK2_FIRMWARE_2026-09-16.uf2",
        ".agents/skills/simplesensorsync-use/assets/config-2027-defaults.json",
        ".agents/skills/simplesensorsync-use/references/troubleshooting.md",
    ):
        print(f"  {p}: {'有' if (REPO / p).exists() else '未找到'}")

    if problems:
        print("\n发现的问题:")
        for item in problems:
            print(f"  - {item}")
        print("按 troubleshooting.md 处理。")
    else:
        print("\n未发现核心环境问题。")
    return 1 if (args.strict and problems) else 0


if __name__ == "__main__":
    sys.exit(main())
