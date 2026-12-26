#!/usr/bin/env python3
"""Read or write SimpleSensorSync (V4-2027) configuration over the USB serial port.

Examples:
    python3 board_config.py read  --port /dev/ttyACM0
    python3 board_config.py write --port /dev/ttyACM0 --json '{"f":"cfg","hz_cam_1":20}'
    python3 board_config.py write --file ../../assets/config-2027-defaults.json

The board validates values itself. This tool only checks JSON syntax and a few
structural rules, prints cfg/log frames (trigger/IMU frames are filtered), and
never changes keys that were not included in the frame.

Requires pyserial (`pip install pyserial`).
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
import time

try:
    import serial
    from serial.tools import list_ports
except ImportError:  # pragma: no cover
    serial = None
    list_ports = None

BAUDS = (921600, 115200)
CFG_HINTS = ("hz_cam_1", "hz_imu_2", "duty_cam_1", "typc", "boot_delay", "port")
SKIP_FRAMES = {"t", "imu", "GNGGA", "GPRMC", "GNRMC", "PTNTA", "a", "b"}


def list_candidates() -> list[str]:
    if list_ports is not None:
        ports = list_ports.comports()
        return [p.device for p in ports]
    return sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))


def port_summary() -> str:
    if list_ports is None:
        return ", ".join(list_candidates()) or "(none)"
    parts = []
    for p in list_ports.comports():
        desc = " ".join(x for x in (p.description, p.manufacturer) if x)
        parts.append(f"{p.device} ({desc})" if desc else p.device)
    return ", ".join(parts) or "(none)"


def pick_port(requested: str | None) -> str:
    if requested:
        return requested
    candidates = list_candidates()
    if len(candidates) == 1:
        print(f"使用串口 {candidates[0]}", file=sys.stderr)
        return candidates[0]
    if not candidates:
        raise SystemExit(
            "找不到串口。请连接板子、确认驱动，或用 --port 指定；"
            "Linux 候选通常为 /dev/ttyACM*，也可先执行 --list 查看。"
        )
    raise SystemExit(
        "检测到多个串口，请用 --port 指定：" + ", ".join(candidates)
    )


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="SimpleSensorSync V4-2027 串口配置工具（读 / 写一行 JSON）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="配置写入后板子会保存并重启；重启会短暂断开串口。",
    )
    ap.add_argument("action", choices=("read", "write", "list"), help="操作")
    ap.add_argument("--port", help="串口设备，如 /dev/ttyACM0（仅一个候选时可省略）")
    ap.add_argument("--baud", type=int, default=921600, help="波特率，默认 921600")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--json", dest="payload", help="写入的完整 JSON 帧")
    group.add_argument("--file", help="从文件读取 JSON 帧")
    ap.add_argument(
        "--timeout",
        type=float,
        default=None,
        help="等待输出的秒数（read 默认 2，write 等待重启默认 5）",
    )
    ap.add_argument(
        "--show-trigger",
        action="store_true",
        help="同时打印 t/imu/GNSS 等高频帧（默认过滤）",
    )
    return ap.parse_args()


def require_pyserial() -> None:
    global serial, list_ports
    if serial is not None:
        return
    try:
        import serial as _serial
        from serial.tools import list_ports as _list_ports
    except ImportError:
        raise SystemExit(
            "缺少 pyserial。请先安装：\n"
            "  python3 -m pip install pyserial\n"
            "或在仓库 python 虚拟环境里运行：\n"
            "  cd python && uv sync && uv run python ../.agents/skills/simplesensorsync-use/scripts/board_config.py ..."
        )
    serial = _serial
    list_ports = _list_ports


def load_payload(args: argparse.Namespace) -> dict:
    if args.payload:
        text = args.payload
    elif args.file:
        try:
            with open(args.file, "r", encoding="utf-8") as f:
                text = f.read()
        except OSError as exc:
            raise SystemExit(f"无法读取 {args.file}: {exc}")
    else:
        raise SystemExit("write 需要 --json '<JSON>' 或 --file <路径>")
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"不是合法 JSON: {exc}")
    if not isinstance(obj, dict):
        raise SystemExit("配置必须是一个 JSON 对象")
    if obj.get("f") != "cfg":
        raise SystemExit('配置帧必须包含 "f":"cfg"')
    if "action" in obj:
        raise SystemExit('写入帧不能带 "action"（回读才用 {"f":"cfg","action":"load"}）')
    return obj


def is_cfg(obj: dict) -> bool:
    return obj.get("f") == "cfg" or any(k in obj for k in CFG_HINTS)


def emit(obj: dict, raw: str, args: argparse.Namespace, state: dict) -> None:
    f = obj.get("f")
    if isinstance(f, str) and f.lower() in ("log", "warning", "error"):
        level = str(obj.get("l", f)).upper()
        msg = obj.get("m", obj.get("message", raw))
        print(f"[{level}] {msg}")
        if level in ("WARNING", "ERROR"):
            state["warned"] = True
        return
    if is_cfg(obj):
        state["cfg"] = obj
        print(json.dumps(obj, ensure_ascii=False, indent=2))
        return
    if f in SKIP_FRAMES and not args.show_trigger:
        return
    print(raw)


def drain(ser, seconds: float, args: argparse.Namespace) -> dict:
    """Read lines for up to `seconds`; stop early on disconnect."""
    state = {"cfg": None, "warned": False, "disconnected": False}
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            raw_bytes = ser.readline()
        except serial.SerialException:
            state["disconnected"] = True
            break
        if not raw_bytes:
            continue
        raw = raw_bytes.decode("utf-8", "replace").strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            print(raw)
            continue
        if not isinstance(obj, dict):
            print(raw)
            continue
        emit(obj, raw, args, state)
    return state


def main() -> int:
    args = parse_args()
    if args.action == "list":
        print(port_summary())
        return 0
    require_pyserial()
    port = pick_port(args.port)

    try:
        ser = serial.Serial(port=port, baudrate=args.baud, timeout=0.2)
    except serial.SerialException as exc:
        raise SystemExit(
            f"无法打开 {port} @ {args.baud}: {exc}\n"
            "检查：设备是否存在、是否被 Studio/其他 SDK 占用、当前用户是否在 dialout 组"
            "（或临时 sudo chmod 666 " + port + "）。"
        )

    try:
        if args.action == "read":
            request = {"f": "cfg", "action": "load"}
            print(f"-> {json.dumps(request, ensure_ascii=False)}  [{port} @ {args.baud}]", file=sys.stderr)
            ser.write((json.dumps(request) + "\n").encode("ascii"))
            ser.flush()
            timeout = 2.0 if args.timeout is None else args.timeout
            state = drain(ser, timeout, args)
            if state["cfg"] is None:
                print(
                    "未收到 cfg 回读帧。检查是否为 2027 固件/波特率 921600、串口是否被占用；"
                    "老固件可能不支持回读。",
                    file=sys.stderr,
                )
                return 1
            return 0

        payload = load_payload(args)
        text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        print(f"-> {text}  [{port} @ {args.baud}]", file=sys.stderr)
        ser.write((text + "\n").encode("utf-8"))
        ser.flush()
        timeout = 5.0 if args.timeout is None else args.timeout
        state = drain(ser, timeout, args)
        if state["warned"]:
            print(
                "板子返回了 WARNING/ERROR：配置可能部分或全部未写入，请回读确认。",
                file=sys.stderr,
            )
            return 2
        if state["disconnected"]:
            print("串口已断开，板子正在重启。等待约 5 秒后用 read 回读确认。")
        else:
            print("配置帧已发送。若板子未重启，用 read 回读确认最终值。")
        return 0
    finally:
        try:
            ser.close()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
