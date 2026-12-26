---
name: simplesensorsync-use
description: "Use when helping someone set up, flash, configure, build, or run InfiniteSense SimpleSensorSync (V3/V4/MINI) multi-sensor sync hardware and SDK. Covers wiring sensors to PWM/PPS, flashing FIRMWARE_2027_Preview.uf2 or 2026 firmware, changing frequency/duty/IP over USB or Ethernet, building C++ examples, writing a custom Sensor or adapting a camera/IMU/GPS source (C++ and Python), ROS/ROS2, subscribing to imu_1/cam_*/gps topics, the Python CLI/SDK, PTP/GPS timestamp sync, and diagnosing no-data, wrong-rate, or timestamp problems. 触发词：简测同步板、SimpleSensorSync、InfiniteSense、infinite_sense、多传感器同步、触发同步、固件配置、V4-2027、相机/IMU/雷达/GPS 同步、PPS、PWM、时间戳对时、自定义传感器、接入相机。"
---

# SimpleSensorSync 快速上手

这个仓库是一套“同步板 + SDK”的多传感器时间同步方案：同步板给相机/外接 IMU 发 PWM 触发、给雷达和 GPS 处理 PPS，主机通过 USB 或网口用一套 JSON 协议与板子交换 UTC 时间戳；C++ SDK 把原始帧转成 `imu_1`、相机 topic、`gps` 等 ZeroMQ 数据，Python 侧提供 CLI/SDK 和触发统计（当前没有 GUI，也不采集相机图像）。

目标：先让用户最快看到数据，再按需解释协议。文档有旧页面和与源码不一致的地方，下面写的是按源码和 2027 文档核对过的可用路径。

## 先定位：你在哪一步

| 用户要做的事 | 先读 |
|---|---|
| 第一次接板子、接线、烧固件、改参数 | 本页「从零跑通」→ `references/hardware.md` → `references/firmware.md` |
| 编译/运行 C++ 示例、ROS | `references/cpp-sdk.md` |
| 接入新相机/IMU/GPS 或写自己的 Sensor（C++/Python） | `references/sensor-integration.md` |
| 用 Python CLI/SDK、监听本地 topic | `references/python-sdk.md` |
| 报文格式、时间基准、PTP、状态位、500Hz 限制 | `references/protocol.md` |
| 没有数据/频率不对/时间戳错/端口报错 | `references/troubleshooting.md` |
| 需要直接下发或回读配置 | `scripts/board_config.py`、`scripts/check_env.py` |

若无特殊说明，命令都在仓库根目录执行（skill 目录是 `.agents/skills/simplesensorsync-use`，仓库根是它的上三级）。先读 `references/troubleshooting.md` 的“文档/源码不一致清单”能避开最常见的坑。

## 从零跑通（按顺序）

### 1. 确认硬件和固件版本

- 硬件：V4、V3 或 MINI；2026-09-16 之后板载 IMU 改为 ICM42670P。
- 固件代际决定了配置键名，**不要把 V4-2026 的 cfg 发给 V4-2027**：
  - V4-2027 预览固件是 `firmware/FIRMWARE_2027_Preview.uf2`；配置键有 `duty_cam_1`、`typc`、`boot_delay`、`gps_enable` 等。
  - V4-2026 及更早固件（`SDK2_FIRMWARE_*.uf2`）用 `cam1_ms`、`uart_0_baud_rate`、`use_gps`、`xtal_diff`、`version` 等。
- 板子在线时，2027 固件可用回读确认：发送 `{"f":"cfg","action":"load"}`；看到返回配置里有 `duty_cam_1`/`typc`/`boot_delay` 就说明是 2027。2026 固件没有这套回读语义时，按固件文件日期/已发过的配置判断。
- 详细烧录、恢复出厂、参数表见 `references/firmware.md`。

### 2. 接线与上电

- 供电 10–24V（推荐 12V）；注意 3.3V/5V 辅助电源的电流限制。
- 相机/外接 IMU 接 PWM 触发口（上升沿有效）；雷达接 PPS 输出（Lidar 口，默认 9600）；GPS 接 GPS 口（默认 115200，3.3V 电平）。
- **网口默认 `192.168.1.188:8888`**；主机网卡配到同一网段，例如 `192.168.1.100/24`，然后 `ping 192.168.1.188`。
- 插着可用的网线时板子走网口，否则走 Type-C 串口；换连接方式后**重新上电**，不要指望热切换。串口通常是 `/dev/ttyACM0`，需要读权限（临时 `sudo chmod 666 /dev/ttyACM0`，或把用户加入 `dialout` 组后重新登录）。
- 接线图和传感器注意点见 `references/hardware.md`。

### 3. 配置板子

推荐用官方 Studio（Chrome/Edge，需能打开串口）：

- V4-2027：https://infinitesenselab.github.io/products/simplesensorsync/studio.html?fw=2027
- 先“读取”，再改频率/占空比/网络参数，点“写入”；板子保存后会自动重启（LED 熄灭约 5 秒，串口可能从 ACM0 变 ACM1）。
- 同一时刻只能有一个程序占用 `/dev/ttyACM*`：关掉 Studio/cutecom/其他终端再启动 SDK。

也可以命令行直接发 JSON（一行一条，末尾回车）。2027 全量默认配置保存在 `assets/config-2027-defaults.json`，只改频率可以只发差异：

```bash
# 回读 2027 配置（不保存、不重启）
python3 .agents/skills/simplesensorsync-use/scripts/board_config.py read --port /dev/ttyACM0 --baud 921600

# 只把 4 路相机改到 20Hz；未出现的键保持原值
python3 .agents/skills/simplesensorsync-use/scripts/board_config.py write \
  --port /dev/ttyACM0 --baud 921600 \
  --json '{"f":"cfg","hz_cam_1":20,"hz_cam_2":20,"hz_cam_3":20,"hz_cam_4":20}'
```

配置成功可观察：改 `hz_cam_1` 后 CAM1 触发 LED 以对应频率闪烁；PPS 灯 1Hz。2027 配置键不完全兼容 2026，详见 `references/firmware.md`。

### 4. 编译并运行 C++ SDK 最小示例

依赖（Debian/Ubuntu）：`sudo apt-get install -y libzmq3-dev`；要跑 VideoCam 再装 OpenCV；NetCam 使用仓库内 `mvcam` 的海康库；ROS 节点只在检测到 rclcpp/catkin 时才生成。

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

运行（SDK 会先等 2 秒再初始化传感器，保持进程运行）：

```bash
# 网口；默认参数是 USB /dev/ttyACM0
./build/example/NetCam/net_cam net

# 监听 1 秒，打印内部 topic 及计数
./build/tools/monitor/monitor
```

看到 `imu_1` 的 `time_stamp_us`、Accel、Gyro、Temp 就说明同步器->板子->SDK 链路通了。`net_cam uart` 走 `/dev/ttyACM0@921600`；无参数也默认走 USB。运行中的其他示例与路径见 `references/cpp-sdk.md`。

### 5. Python CLI/SDK

```bash
cd python
uv sync                # 或自己建 venv 后 pip install numpy pyserial pyzmq
# 先改 python/main.py:25 的 IP，再运行：
uv run python main.py
```

当前仓库没有 `gui_main.py` 或 PyQt 依赖；Python 侧只有 `main.py` 命令行示例和 `infinite_sense_core` 库。`main.py:25` 写的是错误 IP `192.168.192.188`，应改成板子默认的 `192.168.1.188`（或改用 `set_usb_link`）。`DemoSensor` 不采集数据；Python 会把 IMU 以 JSON 发布到本地 ZeroMQ `tcp://127.0.0.1:4565` 的 `imu_1`，不会发布相机图像。更多说明、可运行脚本与已知源码问题见 `references/python-sdk.md`。

## 关键事实与坑（都已核对源码）

1. **例程的 `net_ip` 是 `192.168.1.188`，不是 `192.168.192.188`**。`python/main.py:25` 写错了；板子默认 IP 以板内配置为准。
2. **`Sensor::SetParams` 是整体覆盖不是合并**（`infinite_sense_core/include/sensor.h`：`params = params_in`）。示例里为了每路相机各调一次 `SetParams`，实际只有最后一次映射留下来；自己写多相机时应一次传入完整 `std::map`，并检查所有相机名都能在 `params` 中找到。
3. **`CustomCam` 示例只是骨架**：`Start()` 只给 `cam_1` 起线程且没有设置 `is_running=true`（应先 `Enable()`），`Receive` 也不看传入的名字。复制它做自定义传感器时，要给 `params` 中每个名字各起一个线程并先启用。
4. **时间戳单位是微秒**，来自同步板的触发帧。相机/IMU 数据应使用 `GET_LAST_TRIGGER_STATUS(...)` 取到的触发时间，而不是主机收到数据的时刻；转换到 ROS 时 `rclcpp::Time(us * 1000)`（ROS 用纳秒）。保持 SDK/Python 运行，板子的时钟才会持续跟随主机 UTC。
5. **触发状态 8 位掩码**：bit0 板载 IMU、bit1 外接 IMU、bit2–5 CAM1–CAM4、bit6 PPS 输出、bit7 RTK PPS 输入。原始帧 `{"f":"t","s":5,"t":11325745,"c":12}` 的 `t` 是微秒、`c` 是节拍计数。
6. **2027 参数范围**：频率是整数 0–500Hz（超过压到 500，小数被拒并保留原值），0 关闭；占空比 0.1–100%（支持一位小数，0 关闭），触发上升沿有效。`duty_pps` 10% @1Hz = 100ms。网页文档中“20Hz 50% = 50ms”是笔误，按定义应为 25ms；实测以 LED/示波器为准。
7. **2027 配置错误不会让整帧报错**：未知键保持原值，非法值回一条 `f=log, l=WARNING` 日志帧，原值继续生效；改完用 `action:"load"` 回读核对。2026 的旧键在 2027 上会被忽略并使用默认值，所以刷完 2027 必须重新下发配置。
8. **Python 侧已知问题**：`data.py:117` 的 GPS 分支调用的是 `Messenger.pub(...)`（类而不是单例，会抛 `TypeError`），且只处理 `GNGGA`；需要 GPS 时改为 `Messenger.get_instance().pub("gps", ...)`。`process_log_data` 未实现，日志帧会被忽略。当前没有 GUI、没有配置文件持久化，也不采集相机。
9. **示例主循环是 `while(true)`，后面 `synchronizer.Stop()` 永远到不了**；不要照抄到需要退出的程序里，自己加信号处理/退出条件。程序退出时记得停同步器并关闭串口，否则下次可能占用端口。
10. **文档以 2027 页和源码为准**：旧 wiki 的 netlify 配置工具已过时；文档里的 `requirements.txt`/`~/.config/.../config.json` 在当前 Python 代码中不存在。官方最新文档：https://infinitesenselab.github.io/products/simplesensorsync/index.html ，协议/固件页 `docs.html?doc=protocol-v4-2027`、`docs.html?doc=firmware-v4-2027`。

## 验证清单

- 板子：配置后 CAM 触发 LED 按频率闪、PPS 灯 1Hz；串口/Wireshark 能看到板子上报。
- 网络：`ping 192.168.1.188` 通；SDK 运行时 `./build/tools/monitor/monitor` 应看到 `imu_1` 有计数（板载 IMU/航姿解算约 200Hz，`imu_enable` 需为 true；`hz_imu_2` 只影响外接 IMU 的触发频率，不代表 `imu_1` 的发布率）。
- C++：`net_cam net` 打印 IMU 时间戳/加速度/角速度；VideoCam 需要 OpenCV + 实际相机节点。
- 相机：MVS 等工具单独看帧率等于设定 `hz_cam_*`；多相机可拍快速时钟/晃动物体对比触发时刻。
- 雷达：运行 SDK 后看雷达上位机 GPS Sync 状态，UTC 时间在几秒内更新；Livox 需按 `references/hardware.md` 处理授时报文与 LVI 驱动。
- 多个传感器：把各自的时间戳打印出来，差值应小于一个触发周期/毫秒级，不要用主机收到数据的时刻比较。

## 资源索引

- `references/firmware.md` — 固件烧录、2027/2026 配置键、恢复出厂、Studio/串口配置、脚本用法。
- `references/hardware.md` — 引脚、电源、PWM/PPS/GPS/雷达接线和传感器验证。
- `references/cpp-sdk.md` — 构建目标、核心 API、示例、CustomCam/ROS、常见修改点。
- `references/sensor-integration.md` — 新相机/IMU/GPS 接入流程、C++ Sensor 完整模板、Python 鸭子类型 sensor、验证清单。
- `references/python-sdk.md` — 安装、CLI/SDK、模块、Messenger topic、已知源码问题。
- `references/protocol.md` — cfg/log/a/b/GNSS/t/imu 帧、PTP、时间基准、网络回退、2026 差异。
- `references/troubleshooting.md` — 症状→检查→修复清单，文档与代码不一致项。
- `assets/config-2027-defaults.json`、`assets/config-2026-example.json` — 可直接复制的配置模板。
- `scripts/board_config.py` — 串口回读/下发配置（支持 pyserial）；`scripts/check_env.py` — 本机依赖、串口、网络连通性检查。
