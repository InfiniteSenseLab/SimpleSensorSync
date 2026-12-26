# Python SDK：CLI、核心库与本地 topic

Python 侧是主机端同步/监控工具，当前仓库只包含 `Synchronizer`、串口/网口收包、PTP 对时、触发统计、ZeroMQ 发布和 `main.py` 命令行示例。**PyQt GUI 已从仓库移除**；Python 侧也没有相机驱动或图像采集实现，`cam_1` 等 topic 需要由 C++ Sensor（或你自己的发布端）产生。需要给新相机/传感器打触发时间戳时，优先按 `sensor-integration.md` 写 C++ Sensor。

## 1. 安装

要求 Python ≥3.10。仓库没有 `requirements.txt`，依赖在 `python/pyproject.toml`：

```
numpy>=2.2.6, pyserial>=3.5, pyzmq>=27.0.1
```

推荐（仓库有 `python/uv.lock`）：

```bash
cd python
uv sync
uv run python main.py
```

没有 `uv` 时：

```bash
cd python
python3 -m venv .venv
source .venv/bin/activate
pip install "numpy>=2.2.6" "pyserial>=3.5" "pyzmq>=27.0.1"
python main.py
```

必须在 `python/` 目录运行，或把 `python/` 加入 `PYTHONPATH`，否则 `infinite_sense_core` 无法导入。Windows 串口名是 `COMx`，Linux 是 `/dev/ttyACM*` 或 `/dev/ttyUSB*`；串口用户需在 `dialout` 组或临时 `chmod 666`。

## 2. CLI 示例（`main.py`）

`python/main.py` 是一个最小演示，不解析命令行参数：

```python
synchronizer.set_net_link("192.168.192.188", 8888)  # 第 25 行：IP 写错了
```

**先把第 25 行改成 `192.168.1.188`**（板子默认 IP），或改成 `synchronizer.set_usb_link("/dev/ttyACM0", 921600)`；然后：

```bash
cd python
uv run python main.py
```

- `DemoSensor` 只打印初始化/启动/停止日志，不采集任何数据；它的 `while True` 捕获 `Ctrl+C` 后会调用 `synchronizer.stop()`。
- `main.py` 订阅 `imu_1` 和 `cam_1`，但 Python 当前不会发布相机 topic，所以 `cam_1` 不会收到数据。
- `main.py:25` 的错误 IP 会让网口模式连不上板子；板子默认地址以板内配置为准，出厂默认是 `192.168.1.188:8888`。

## 3. 最小可用脚本

```python
import logging
import time

from infinite_sense_core.infinit_sense import Synchronizer
from infinite_sense_core.message import Messenger

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def main():
    sync = Synchronizer()
    sync.set_net_link("192.168.1.188", 8888)
    # 二选一：sync.set_usb_link("/dev/ttyACM0", 921600)

    # 先在主线程创建单例，避免收包线程和主线程同时首次创建而争抢 4565 端口
    messenger = Messenger.get_instance()
    messenger.sub("imu_1", lambda data, size: print(f"imu_1: {size} bytes"))

    sync.start()
    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        sync.stop()


if __name__ == "__main__":
    main()
```

`sync.start()` 无返回值；如果串口打开/传感器初始化失败，异常可能只出现在日志里。串口要在 `set_usb_link` 时就已打开成功（`UsbManager` 构造时打开），否则 `start()` 只会打印错误。

## 4. 生命周期与 API

| 方法 | 行为与注意点 |
|---|---|
| `Synchronizer()` | 初始化状态，打印 ASCII 横幅；不会自动打开链路 |
| `set_net_link(ip, port)` | 立即构造 `NetManager`，构造时发送一个 8 字节小端主机微秒包；随后 `start()` 才启动收/发线程 |
| `set_usb_link(dev, baud)` | 立即构造 `UsbManager` 并打开串口（`timeout=1`），同时把 `net_manager` 设为 `None` |
| `use_sensor(obj)` | 保存鸭子类型对象，不校验接口；仅要求 `initialization()/start()/stop()` |
| `start()` | 先启动 net/serial 线程；有 sensor 时等待 2 秒，再调 `initialization()`、`start()`；整个方法只有一个 try/except，出错只记日志且后续步骤会被跳过 |
| `stop()` | 依次停止 net、serial、sensor；整个方法只有一个 try/except，前一步抛错会跳过后续停止步骤；不关闭 `Messenger` 的 pub/sub 线程 |

- 只选一种链路：先 `set_usb_link` 再 `set_net_link` 会残留两个 manager（当前实现不会清掉 serial），不建议这样用。
- `set_net_link` 的构造会立即向目标 IP 发握手包，即使还没 `start()`；目标不可达时不一定马上报错。
- `logging.info` 默认不显示，建议像上面示例一样配置 `logging.basicConfig(level=logging.INFO)`，否则看不到 `Synchronizer Started./Stopped.`。
- 需要在退出时可靠关串口/停线程，把 `sync.stop()` 放在 `finally`。
- `start()`/`stop()` 不是“每步独立捕获”：`stop()` 里若 `net_manager.stop()` 抛异常，`serial_manager.stop()` 和 `sensor.stop()` 都不会执行；传感器 `stop()` 里也要尽量自己处理异常。

## 5. 模块与数据

| 模块 | 作用 |
|---|---|
| `infinite_sense_core/infinit_sense.py`（注意拼写） | `Synchronizer` 生命周期与链路选择 |
| `net.py` | UDP 非阻塞收帧、NDJSON 解码；10ms 发送 PTP；构造时发 8 字节握手包 |
| `usb.py` | pyserial 收行、PTP 发送；收线程有外层 try/except；`stop()` 设标志并 join |
| `ptp.py` | `a`/`b` 帧处理：`a` 记 t1/t2，`b` 用 t3/t4 计算 delay/offset 并回发 |
| `data.py` | `TriggerEvent`、`TriggerProcessor`、`get_trigger_processor()`、`process_*_data` |
| `message.py` | `Messenger` 单例：bind `tcp://127.0.0.1:4565`，提供 `pub(topic, str)` / `sub(topic, cb)` |
| `times.py` | `precise_sleep`（忙等末尾）与 `get_current_time_us()` |
| `main.py` | 命令行演示；无参数解析，IP 有误 |

收包处理逻辑：

1. 每行/每个 UDP 包先 `json.loads`，再按顺序调用 `ptp.receive_ptp_data`、`process_trigger_data`、`process_imu_data`、`process_gps_data`、`process_log_data`。
2. `f=="t"` 的触发帧只更新全局 `TriggerProcessor` 的统计并调用注册的回调，**不会发布到 ZeroMQ**。
3. `f=="imu"` 发布 `imu_1`，payload 是 JSON：`{"time_stamp_us","a":[3],"g":[3],"temperature","q":[4]}`；`time_stamp_us` 单位微秒。
4. `f=="GNGGA"` 才进入 GPS 分支；`f=="log"` 的 `process_log_data` 是空实现，日志帧被忽略。
5. Python 不发布 `cam_1` 等相机帧，也没有读取相机 SDK 的代码。

### 触发统计回调

```python
from infinite_sense_core.data import get_trigger_processor

def on_trigger(event):
    print(event.timestamp_us, event.triggered_devices)

get_trigger_processor().add_callback(on_trigger)
```

`TriggerEvent.status` 是 8 位掩码，位名依次是 `IMU_1, IMU_2, CAM_1, CAM_2, CAM_3, CAM_4, LASER, GPS`。`get_trigger_processor().get_device_stats("CAM_1")` 返回 `{"last_trigger_time": int, "trigger_count": int}`。

**回调死锁坑**：`TriggerProcessor.process_trigger_data` 在持有内部 `Lock` 时执行用户回调。回调里不要调用 `add_callback/remove_callback/get_device_stats`（它们也会拿同一把非递归锁）；需要跨线程处理时，把事件放进 `queue.Queue` 或普通变量，交给自己的线程处理。

## 6. 自定义 Python 传感器

Python 的 `use_sensor` 只是鸭子类型调用，不是 C++ `Sensor` 基类：对象的 `initialization()` 在链路启动并被等待 2 秒后调用，`start()` 随后调用，`stop()` 在 `Synchronizer.stop()` 中最后调用。返回值和异常约定与 C++ 不同，详见 `sensor-integration.md` 的 Python 章节。

- Python 没有 `SetParams`/触发设备映射，也没有 `Receive(handle, name)` 接口；需要每帧精确触发时间戳的相机应写 C++ Sensor。
- 如果只是模拟数据或低频旁路，可以用 `Messenger.get_instance().pub("my_topic", json_string)` 发布 JSON 字符串；Python 的 payload 是字符串，不是 C++ 结构体二进制。
- 触发统计可用 `get_trigger_processor().get_device_stats("CAM_1")["last_trigger_time"]` 读取，但它只是“最近一次触发”，没有按帧配对语义，高频/多相机不要依赖它做精确同步。

## 7. 已知源码问题（按源码核对）

1. **`python/main.py:25` IP 错**：`192.168.192.188` → `192.168.1.188`。
2. **`data.py:117` GPS 分支调用方式错**：`Messenger.pub("gps", json.dumps(gps))` 会抛 `TypeError: Messenger.pub() missing 1 required positional argument: 'metadata'`；应为 `Messenger.get_instance().pub("gps", json.dumps(gps))`。而且只处理 `GNGGA`，`GPRMC/GNRMC/PTNTA` 会被忽略。
   - `NetManager.receive` 只在 JSON 解析处有 try/except，`process_gps_data` 的异常会直接终止收包线程；网口模式下收到 GGA 后可能停止收数据。
   - `UsbManager.receive` 用大 try/except 包住循环，异常会打印 `[ERROR] Receive thread exception`，循环仍可继续，但每帧 GGA 都会报错。
   - 不修代码时临时规避：配置 `gps_enable:false`，或不要在 Python 中启用 GPS。
3. **触发回调在锁内执行**：见上一节，回调里调 `TriggerProcessor` 的方法会死锁。
4. **`Messenger.get_instance()` 不是线程安全的懒加载**：`if _instance is None` 后直接构造；多线程首次调用可能创建两个实例，第二个 bind 4565 失败。启动链路前在主线程调用一次即可规避。
5. **C++ 与 Python 抢 4565**：两边 `Messenger` 都会对 `tcp://127.0.0.1:4565` 执行 PUB bind。同一时刻只能有一个发布进程；外部程序请用 SUB `connect`，不要 bind。失败时打印 `[ERROR] Net initialization error`。
6. **未捕获的收包异常**：`NetManager.receive` 对 `process_*` 抛出的异常（例如缺字段导致 `KeyError`）没有保护；串口侧会吞掉并继续。长时间运行要留意线程是否已退出。
7. **无 GUI/配置持久化**：仓库已删除 `python/gui/`、`gui_main.py` 和 PyQt 依赖；旧文档里的 GUI 截图、`~/.config/.../config.json` 等均不适用于当前代码。
8. **`Messenger.sub` 的线程**：每个订阅创建 daemon 线程，循环 `recv_string`，没有单订阅取消接口；进程退出时线程随进程结束。不要在回调里做长阻塞操作。
9. **`Messenger.sub` 只解码 UTF-8 字符串**：内部调用 `recv_string()`；订阅 C++ `PubStruct` 的二进制（`ImuData`/`CamData`）会抛 `UnicodeDecodeError` 并让订阅线程退出。C++ 发布者请用 C++ `SubStruct`；Python 要收二进制只能自己用 pyzmq `recv()` 并按相同内存布局解析。

## 8. 验证

1. 在 `python/` 下启动脚本，应看到 `Messenger` 的 `[INFO] Link Net: tcp://127.0.0.1:4565`（首次创建单例时）以及 NetManager/USB manager 的启动日志；`Synchronizer Started.` 需要配置 INFO 日志才可见。
2. 板子配置成功后，Python 应发布 `imu_1`；用外部 SUB 验证（订阅端 `connect`，不要 bind）：

   ```python
   import json
   import zmq

   ctx = zmq.Context()
   sub = ctx.socket(zmq.SUB)
   sub.connect("tcp://127.0.0.1:4565")
   sub.setsockopt_string(zmq.SUBSCRIBE, "imu_1")
   while True:
       topic = sub.recv_string()
       payload = sub.recv_string()
       print(topic, len(payload), json.loads(payload)["time_stamp_us"])
   ```

3. 也可以用 `./build/tools/monitor/monitor` 看 1 秒内的 topic 计数；它自己 `connect`，可以和 Python 进程同时运行。但不要同时启动 C++ SDK 和 Python 两个 `Messenger` 发布者。
4. 网口/串口、板子配置或权限问题按 `troubleshooting.md` 查；Python 与 C++ 的 `imu_1` payload 格式不同（Python 是 JSON，C++ 是 `ImuData` 内存结构），不要用同一份解析代码硬套。

## 9. 文档来源

- 旧 wiki 的 Python 页面包含 GUI、`requirements.txt`、`config.json` 等已过时内容；以本页和 `python/` 源码为准。
- 官方文档：<https://infinitesenselab.github.io/index.html>；协议/固件页见 `protocol.md` 与 `firmware.md`。
