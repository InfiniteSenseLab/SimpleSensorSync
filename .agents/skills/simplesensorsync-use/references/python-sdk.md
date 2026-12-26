# Python SDK：GUI、CLI 与本地 topic

Python 侧是主机端监控/工具，不包含相机驱动；它通过串口或网口解析板子的 JSON 帧，做触发统计、IMU 数据发布到本地 ZeroMQ，并提供 PyQt GUI。C++ 示例里的相机采集在 Python 中没有对应实现。

## 1. 安装

要求 Python ≥3.10。仓库没有 `requirements.txt`（wiki 里的这条已过时）；依赖在 `python/pyproject.toml`：

```
numpy, pyqt6, pyqtgraph, pyserial, pyzmq
```

推荐（仓库有 `python/uv.lock`；`uv` 锁文件的 root 是 virtual，`.venv` 只装依赖，源码通过当前目录导入）：

```bash
cd /home/lyy/project/SimpleSensorSync/python
uv sync
uv run python gui_main.py          # GUI
uv run python main.py              # CLI（先改 IP，见下）
```

没有 uv 时：

```bash
cd python
python3 -m venv .venv && source .venv/bin/activate
pip install numpy pyqt6 pyqtgraph pyserial pyzmq
python gui_main.py
```

系统 python 不一定装有这些包；先检查 `python3 -c "import serial, zmq, PyQt6"`。GUI 需要图形桌面（无 X/Wayland 会启动失败或需要 Xvfb）。Windows 串口名是 `COMx`，Linux 是 `/dev/ttyACM*` 或 `/dev/ttyUSB*`；用户需在 `dialout` 组或临时 `chmod 666`。

## 2. GUI

`cd python && uv run python gui_main.py`（或 `python gui_main.py`）。

流程：

1. 菜单 `设置 → 连接配置`。
2. 网络连接：默认 IP `192.168.1.188`、端口 `8888`；串口连接：选 `/dev/ttyACM0` 等设备。**串口波特率默认显示 115200，板子 SDK 链路是 921600，必须手动改成 921600**，否则读不到/乱码。
3. 点确定后进入“监控 → 开始监控（F5）/停止监控（F6）”。需要先配置连接，否则状态栏提示“请先配置连接参数”。
4. GUI 通过 `TriggerProcessor` 显示各路触发/统计，通过 `Messenger` 发布 `imu_1`；没有相机图像显示/采集。

已知限制（按源码核对）：

- **配置不持久化**：对话框没有写入配置文件；每次启动都要重选。文档提到的 `~/.config/SimpleSensorSync/config.json` 在当前代码中不存在。
- “PTP 接口”输入框（默认 `eth0`）只存在于对话框，不参与实际连接或对时；数据位/停止位/校验位高级选项也没有传给 `UsbManager`（`serial.Serial(port, baudrate, timeout=1)` 只用端口和波特率）。
- 关闭窗口会调用 `stop_monitoring()`；若之前通过串口打开失败，错误在 stderr/终端里看。
- 与 C++ 示例同时运行会抢串口，而且本地 ZeroMQ 发布端 4565 端口只能 bind 一次（见第 5 节）。

## 3. CLI（`main.py`）

`python/main.py` 是一个最小示例：

```python
synchronizer.set_net_link("192.168.192.188", 8888)   # 第 25 行：源码里的 IP 写错了
sensor = DemoSensor()
synchronizer.use_sensor(sensor)
synchronizer.start()
messenger = Messenger.get_instance()
messenger.sub("imu_1", imu_callback)
messenger.sub("cam_1", image_callback)
```

**先修第 25 行**：改成 `synchronizer.set_net_link("192.168.1.188", 8888)`（或改用 `set_usb_link("/dev/ttyACM0", 921600)`）。然后 `cd python && uv run python main.py`。`DemoSensor` 只是打印日志的假传感器，没有真实采集。`while True` 捕获 `Ctrl+C` 后会 `synchronizer.stop()`。

和你自己代码集成时：

```python
from infinite_sense_core.infinit_sense import Synchronizer   # 文件名是 infinit_sense.py
from infinite_sense_core.message import Messenger

sync = Synchronizer()
sync.set_net_link("192.168.1.188", 8888)      # 或 set_usb_link("/dev/ttyACM0", 921600)
# sync.use_sensor(my_sensor)                  # 可选，Python 没有内置相机 Sensor
sync.start()                                   # 启动收线程；有 sensor 时等 2s 后初始化

def on_imu(msg_bytes: bytes, size: int):
    # msg_bytes 是 JSON bytes
    ...

Messenger.get_instance().sub("imu_1", on_imu)
```

`Synchronizer.start()` 会启动 NetManager/UsbManager 的接收与 10ms PTP 发送线程；`stop()` 关闭它们。要串口就 `set_usb_link`，要网口就 `set_net_link`（会新建 NetManager）；先设好再 `start`。

## 4. 模块与数据

| 模块 | 作用 |
|---|---|
| `infinite_sense_core/infinit_sense.py`（注意拼写） | `Synchronizer`：`set_net_link(ip,port)`、`set_usb_link(dev,baud)`、`use_sensor(obj)`（需有 `initialization/start/stop`）、`start/stop` |
| `net.py` | UDP 收帧线程（解码 NDJSON）+ 10ms PTP 发送；构造时还发一个 8 字节小端主机微秒包 |
| `usb.py` | pyserial 收行 + PTP 发送；收线程异常会被捕获并继续 |
| `ptp.py` | `Ptp`：`{"f":"a","a":t_us}` / `{"f":"b","a":delay,"b":offset}` 计算 |
| `data.py` | `TriggerProcessor`/`TriggerEvent`、`process_trigger_data`、`process_imu_data`、`process_gps_data`、`process_log_data` |
| `message.py` | `Messenger`：本地 ZMQ PUB/SUB，endpoint 默认 `tcp://127.0.0.1:4565` |
| `times.py` | `precise_sleep`、`get_current_time_us()` |
| `gui/` | PyQt6 主窗口、配置对话框、设备面板/触发指示/信号图表 |

数据行为：

- `process_trigger_data` 处理 `f=="t"` 的帧，生成 `TriggerEvent(timestamp_us, status)`，更新统计并调用 GUI/自己注册的回调；状态位对应设备名 `IMU_1, IMU_2, CAM_1..CAM_4, LASER, GPS`。它**不**把原始 `t` 帧发布到 ZeroMQ。
- `process_imu_data` 处理 `f=="imu"`，发布 topic **`imu_1`**，payload 是 JSON：`{"time_stamp_us","a":[3],"g":[3],"temperature","q":[4]}`。
- `process_gps_data` 只处理 `f=="GNGGA"`，意图发布 topic `gps`，但有 bug（下节）。
- `process_log_data` 对 `f=="log"` 为空实现，日志帧被忽略。
- `process_log` 等不支持的消息不会转发到 ZeroMQ；没有 `cam_*` 帧来源时不要等相机 topic。
- GUI/CLI 的 `Messenger.sub(topic, callback)` 回调参数是 `(bytes, size)`；`pub(topic, metadata_str)` 发两帧字符串。Python 的 `imu_1` 是 JSON，不是 C++ 的 `ImuData` 二进制结构。

## 5. 已知源码问题（重要）

1. **`data.py:117` GPS 分支用错 Messenger 调用**：

   ```python
   # 现在（会抛 AttributeError：pub 不是类方法）
   Messenger.pub("gps", json.dumps(gps))
   # 改成
   Messenger.get_instance().pub("gps", json.dumps(gps))
   ```

   而且只处理 `GNGGA`，`GPRMC/GNRMC/PTNTA` 会被忽略。启用 GPS 且用 Python 时建议修掉；网口模式下 `NetManager.receive` 没有捕获 `process_gps_data` 异常，GGA 帧可能直接让接收线程退出（串口模式的 `UsbManager.receive` 用大 try/except 包住，只会打印错误并继续）。临时规避：配置里把 `gps_enable` 设为 false，或不用 Python 的 GPS。
2. **`main.py:25` IP 错**：`192.168.192.188` → `192.168.1.188`。
3. **没有配置持久化**、**串口默认 115200**、PTP 接口字段未用（见 GUI 限制）。
4. **`Messenger` 的 PUB bind 冲突**：C++ SDK 和 Python 进程都会 bind `tcp://127.0.0.1:4565`；同时只能有一个发布进程。第二个会打印 `[ERROR] Net initialization error`，后续 `pub` 失败。外部想看 topic 请用独立客户端 **connect** 到 4565，不要在自己的脚本里 bind。
5. **`net.py` 构造时会额外发送 8 字节原始时间包**，这是 SDK 内部握手/遗留行为；不要手动发送去解析为 JSON。用默认 SDK 即可。
6. **同名文件** `infinit_sense.py`（少一个 e）；导入路径按文件实际名称。`Synchronizer.use_sensor` 的 sensor 只需鸭子类型 `initialization()/start()/stop()`，不是 C++ 的 `Sensor` 接口。
7. 文档旧页面可能让你 `apt-get`/`pip install requirements.txt` 或编辑 config.json；当前仓库均不存在，按本页安装。

## 6. 验证

1. 修改 IP/波特率后启动 GUI 或 CLI，终端应打印 `[INFO] Link Net: tcp://127.0.0.1:4565`（首次 pub 时）以及 Net/Usb manager 启动。
2. 板子配置成功后，GUI 触发面板应按设定频率更新；或 `build/tools/monitor/monitor` 应看到 `imu_1` 计数接近板载 IMU 频率。注意 monitor 是 C++ 工具，会尝试 bind/使用本地 ZeroMQ？它只 connect；但 **C++ SDK 与 Python 同时运行会抢 4565 的 bind**，所以分开运行：先停 C++ SDK，再跑 Python。
3. 自己起外部订阅（独立进程）：

   ```python
   import zmq, json
   ctx = zmq.Context()
   sub = ctx.socket(zmq.SUB)
   sub.connect("tcp://127.0.0.1:4565")   # connect，不 bind
   sub.setsockopt_string(zmq.SUBSCRIBE, "imu_1")
   while True:
       topic = sub.recv_string()
       payload = sub.recv_string()
       print(topic, len(payload), json.loads(payload)["time_stamp_us"])
   ```

   需要 Python 进程已发布 `imu_1`；C++ SDK 的 `SubStruct` 发布的是二进制结构，不能在 Python 当 JSON 解析。
4. 没有数据时按 `troubleshooting.md` 检查板子配置、IP/串口权限、是否被其他程序占用。

## 7. 文档来源

- wiki 的 Python 使用说明（安装、GUI 操作、CLI、配置文件路径）描述的是旧/计划版本，与当前源码有出入；以本页和 `python/` 源码为准。
- 官网教程：<https://infinitesenselab.github.io/products/simplesensorsync/index.html>；Python 文档页含截图但部分命令已过时。
