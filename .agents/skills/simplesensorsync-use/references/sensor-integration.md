# 传感器接入与适配（C++ Sensor / Python）

目标：把任意相机、IMU、GPS、雷达或模拟数据源接入 SimpleSensorSync，并让每条相机数据带上同步板给出的触发时间戳。先决定走哪条路径：

| 场景 | 推荐路径 | 说明 |
|---|---|---|
| 海康网口相机 | `example/NetCam` / `NetCam_LVI` | 已封装 MVS；LVI 版本要求 10Hz 和修改版驱动 |
| USB/OpenCV 相机 | `example/VideoCam` / `VideoCam_LVI` | 已封装 `cv::VideoCapture`；直接改 `video_config` |
| 新相机/新设备，需要每帧触发时间戳 | **C++ 派生 `Sensor`** | 只有 C++ 能直接调用 `GET_LAST_TRIGGER_STATUS`，并按相机名管理多线程 |
| 模拟数据、低频旁路、Python 侧扩展 | Python 鸭子类型 sensor | 接口只有 `initialization/start/stop`，没有触发映射和逐帧同步语义 |
| ROS 发布 | 在 C++ Sensor 基础上改 ROS 示例 | `main_ros.cpp` / `main_ros2.cpp` 展示时间戳转 ROS 和图像发布 |

## 1. 板卡侧先对齐

1. **物理触发通道**：相机/外接触发源接 PWM 口；板载 IMU 是 `IMU_1`，外接 IMU 是 `IMU_2`，四路相机是 `CAM_1`–`CAM_4`，`LASER`/`GPS` 是 PPS 相关位。
2. **打开硬件触发**：相机自身必须设为外部/硬件触发模式（不是连续自由运行），并匹配触发电平与最小脉宽。
3. **设置触发频率**：2027 固件用 `hz_cam_1`–`hz_cam_4` 等；频率是整数 0–500Hz，0 关闭。相机实际帧率还受曝光、带宽限制。
4. **建立唯一映射**：给每台设备起一个 topic 名，并映射到一个 TriggerDevice，例如：

   | topic / 相机名 | TriggerDevice | 板卡配置 |
   |---|---|---|
   | `front_cam` | `CAM_1` | `hz_cam_1` |
   | `rear_cam` | `CAM_2` | `hz_cam_2` |
   | `left_cam` | `CAM_3` | `hz_cam_3` |

5. **时间基准**：SDK 与板子之间持续跑 PTP 后，触发时间才是主机 UTC 对应的微秒值；不跑 SDK 时，板子时间可能只是上电后的本地计数。

## 2. C++：实现一个可工作的 Sensor

### 2.1 调用顺序

```cpp
Synchronizer sync;
sync.SetNetLink("192.168.1.188", 8888);      // 或 SetUsbLink(dev, 921600)
auto sensor = std::make_shared<MySensor>();
sensor->SetParams({                         // 一次性传完整映射
    {"front_cam", CAM_1},
    {"rear_cam", CAM_2},
});
sync.UseSensor(sensor);
sync.Start();                               // 内部先等 2 秒，再 Initialization() -> Start()
Messenger::GetInstance().SubStruct("imu_1", OnImu);
Messenger::GetInstance().SubStruct("front_cam", OnFrontCam);
// 主线程保持存活；用信号/条件变量决定何时退出
sync.Stop();
```

- **`SetParams` 是整体覆盖**：`params = params_in`。分开调用多次只会留下最后一次映射，多个相机要一次传完整 `std::map`。
- **`Start()` 先等约 2 秒**再调用 `Initialization()`、`Start()`；而且 `Initialization()` 的返回值在 `Synchronizer` 中**没有被检查**，失败后仍会调用 `Start()`。因此在自己的 `Start()` 里检查初始化状态，初始化失败就别启动线程。
- **`Stop()` 会先停链路再停 sensor**；相机线程必须在 sensor 的 `Stop()` 里被 join，不能 detach。
- **`Restart()`** 是基类提供的便利方法：`Stop()` → 等 500ms → `Initialization()`；若 `Initialization()` 返回 false 只记日志、不调用 `Start()`，成功才 `Start()`。你的 `Stop()/Start()` 应可重复调用。

### 2.2 最小可运行模板（模拟相机）

这个例子可编译运行，用 2×2 空图像代替真实相机帧，但线程、触发映射、时间戳和退出流程都是完整的。接真实相机时，把 `Receive()` 里生成 `GMat` 的部分换成相机 SDK 取帧即可。

```cpp
#include "infinite_sense.h"
#include <array>
#include <atomic>
#include <chrono>
#include <iostream>
#include <map>
#include <memory>
#include <string>
#include <thread>

using namespace infinite_sense;

class TriggeredCam final : public Sensor {
 public:
  ~TriggeredCam() override { Stop(); }

  bool Initialization() override {
    // 真实驱动：在这里打开相机/创建句柄，失败返回 false
    initialized_.store(true);
    return true;
  }

  void Start() override {
    if (!initialized_.load() || running_.exchange(true)) return;
    Enable();  // 兼容 Sensor 基类状态
    for (const auto& kv : params) {
      // 每台相机一个线程；不要只启动固定名字
      cam_threads.emplace_back(&TriggeredCam::Receive, this, nullptr, kv.first);
    }
  }

  void Stop() override {
    if (!running_.exchange(false)) return;
    Disable();
    for (auto& t : cam_threads) {
      if (t.joinable()) t.join();
    }
    cam_threads.clear();
    initialized_.store(false);
  }

 private:
  void Receive(void*, const std::string& name) override {
    uint64_t last_trigger_us = 0;
    while (running_.load()) {
      const auto it = params.find(name);
      uint64_t trigger_us = 0;
      if (it == params.end() || !GET_LAST_TRIGGER_STATUS(it->second, trigger_us)) {
        // 还没收到触发帧，或 SetParams 漏了这个名字
        std::this_thread::sleep_for(std::chrono::milliseconds(2));
        continue;
      }
      if (trigger_us == last_trigger_us) {
        // 模拟相机：没有新触发时等待；真实相机在这里阻塞读帧
        std::this_thread::sleep_for(std::chrono::milliseconds(2));
        continue;
      }
      last_trigger_us = trigger_us;

      // 真实驱动：这里应替换成相机 SDK 取到的帧，并转成 GMat
      std::array<uint8_t, 2 * 2 * 3> pixels{};
      CamData data{};
      data.time_stamp_us = trigger_us;  // µs，必须来自触发，不要用主机当前时间
      data.name = name;
      data.image = GMat(2, 2, GMatType<uint8_t, 3>::Type, pixels.data(), true);

      Messenger::GetInstance().PubStruct(name, &data, sizeof(data));
    }
  }

  std::atomic<bool> running_{false};
  std::atomic<bool> initialized_{false};
};

int main() {
  Synchronizer sync;
  sync.SetNetLink("192.168.1.188", 8888);

  auto cam = std::make_shared<TriggeredCam>();
  cam->SetParams({
      {"front_cam", CAM_1},
      {"rear_cam", CAM_2},
  });
  sync.UseSensor(cam);
  sync.Start();

  Messenger::GetInstance().SubStruct("front_cam", [](const void* msg, size_t) {
    const auto* data = static_cast<const CamData*>(msg);
    std::cout << "front_cam trigger_us=" << data->time_stamp_us << std::endl;
  });

  std::this_thread::sleep_for(std::chrono::seconds(10));
  sync.Stop();
  return 0;
}
```

要点：

- `Start()` 必须先 `Enable()`，并且按 `params` 中的所有名字各起线程。`GET_LAST_TRIGGER_STATUS` 的 device 参数从 `params[name]` 取，别忘了一次性传完整 map。
- `GET_LAST_TRIGGER_STATUS` 返回 `false` 表示该位从未触发/没有记录；此时 `time_stamp_us` 应保持 0 或跳过发布，不要拿主机 `now()` 代替。
- `CamData.image` 是 `GMat`；真实相机按 `VideoCam` 的写法转换，例如 `GMat(rows, cols, GMatType<uint8_t, 3>::Type, data).Clone()`。
- `PubStruct` 发送的是 `CamData` 的内存布局。`CamData` 含 `std::string` 和 `GMat` 指针，SUB 端只能按同 ABI/同结构解析，不能当网络协议跨语言传输；Python 端需要 JSON/自定义编码，或直接走 C++ 消费者。
- 真实相机的读取若阻塞很久，`Stop()` 里的 `join()` 也会等；请在驱动层设置读超时/取消标志，或在 `Stop()` 前释放句柄唤醒线程。
- 不要照抄示例的 `while (true)`：它后面的 `sync.Stop()` 永远执行不到。用信号、超时或条件变量让主线程可控退出，并确保 `Stop()` 一定会执行。

### 2.3 用现有示例改

- `VideoCam` / `VideoCam_LVI`：改 `main.cpp` 顶部的 `video_config`（`{名称, 设备ID}`，`-1` 表示不用），按实际相机调整；注意默认示例逐个调用 `SetParams`，会只保留最后一个映射，应改成一次性完整 map（见 2.1）。
- `NetCam`：先把 MVS 相机设为外部触发，并将相机 UserID/名称与 `SetParams`/订阅名对齐；LVI 版本要求 10Hz 触发和对应的修改版 Livox 驱动。
- `CustomCam`：仅作最小骨架。当前示例 `Start()` 只启动固定 `"cam_1"` 且没有 `Enable()`，`main` 还在 `Start()` 后立刻 `Stop()`，不能当可运行模板；上面的 `TriggeredCam` 已补齐这些点。

## 3. Python：鸭子类型 sensor（适合旁路/模拟）

Python 没有 C++ 的 `Sensor` 基类、`SetParams` 和 `Receive`。`Synchronizer.use_sensor(obj)` 只要求对象有：

```text
initialization() -> None/任意   # 链路启动后等待 2 秒再调用
start() -> None                # 紧接着 initialization() 调用
stop() -> None                 # Synchronizer.stop() 最后调用
```

调用流程：`Synchronizer.start()` 捕获 `initialization/start` 的异常并写日志，不向调用方抛出；但它和 `stop()` 都是用一个 try 包住全部步骤，前一步抛错会让后面的 manager/sensor 调用被跳过。传感器要长期采集的话，自己在 `start()` 里起线程，在 `stop()` 里设置停止事件并 join，并在自己的 `stop()` 里处理异常。

下面是一个完整可运行的 Python 示例：订阅线程把最近一次 `CAM_1` 触发时间戳和计数值作为 JSON 发布到 `my_cam`。它不读取真实相机；真实帧需要你在 `_run()` 里替换成自己的驱动数据。

```python
import json
import logging
import threading
import time

from infinite_sense_core.data import get_trigger_processor
from infinite_sense_core.infinit_sense import Synchronizer
from infinite_sense_core.message import Messenger

logging.basicConfig(level=logging.INFO)


class PythonSensor:
    def __init__(self):
        self._stop = threading.Event()
        self._thread = None
        self._counter = 0

    def initialization(self):
        # 在此打开设备或校验参数
        return True

    def start(self):
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None

    def _run(self):
        messenger = Messenger.get_instance()
        while not self._stop.is_set():
            # Python 没有 SetParams/GET_LAST_TRIGGER_STATUS，只能读全局最近触发统计
            trigger_us = get_trigger_processor().get_device_stats("CAM_1")["last_trigger_time"]
            if trigger_us:
                self._counter += 1
                payload = {
                    "time_stamp_us": trigger_us,
                    "counter": self._counter,
                    "source": "python-sensor-demo",
                }
                messenger.pub("my_cam", json.dumps(payload))
            self._stop.wait(0.01)


def main():
    # 在主线程先建单例，避免首次创建与收包线程竞争 4565 端口
    Messenger.get_instance()

    sync = Synchronizer()
    sync.set_net_link("192.168.1.188", 8888)
    sync.use_sensor(PythonSensor())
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

限制与注意点：

- **精确帧级同步用 C++ Sensor**：`get_device_stats("CAM_1")["last_trigger_time"]` 是全局“最近一次”值，没有按帧配对，也没有 `SetParams` 的设备映射；高频/多相机时可能把较早的触发时间套到较新的帧上。
- **payload 只能是字符串**：Python `Messenger.pub(topic, metadata: str)` 发布两帧字符串，不能直接发 C++ 的 `CamData`/`ImuData` 内存结构。图片要自己编码（例如 base64、PNG/JPEG bytes 解码后写文件）或改用 C++。
- **只跑一个发布者**：Python 和 C++ 的 `Messenger` 都会 bind `tcp://127.0.0.1:4565`，同一主机同时只能有一个发布进程。外部监听用 SUB `connect`。
- Python 侧没有内置相机驱动；`python/pyproject.toml` 只依赖 `numpy/pyserial/pyzmq`，用 OpenCV 需自行额外安装并加到依赖。
- Python 的 `Synchronizer.start()` 异常处理较宽，初始化失败不一定让进程退出；启动后要主动检查日志和 topic 输出。

## 4. 验证清单

1. **板卡**：`hz_cam_N` 对应 LED 按频率闪；相机自身软件能看到外部触发帧率；相机名与 topic 一致。
2. **时间戳**：打印每帧 `time_stamp_us`；应与板卡触发同拍，而不是主机 `time.time()`/接收时刻。多相机对比同一快速事件（时钟/晃动）应落在同一触发时刻附近。
3. **topic**：先停掉 C++ 发布进程再单跑 Python（或反过来说，只保留一个发布者）；用 `./build/tools/monitor/monitor` 看 1 秒计数，或独立 SUB 客户端监听。
4. **退出**：发 `Ctrl+C`/停止信号后进程能结束，串口被关闭，下次能重新打开；不会卡在相机读取或 `join()`。
5. **失败排查**：只有 IMU 没有相机 → 查触发模式、接线、`SetParams` 是否整体覆盖、相机名/`params` key 是否一致；时间戳为 0 → 查 `GET_LAST_TRIGGER_STATUS` 是否收到对应触发位、PTP 是否运行；发布后崩溃/退出卡住 → 查线程 join 和 SDK 阻塞读。

更细的板卡、串口、网络和 Python 问题见 `troubleshooting.md` 与 `python-sdk.md`。
