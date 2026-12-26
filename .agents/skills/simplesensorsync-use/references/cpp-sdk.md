# C++ SDK、示例与自定义 Sensor

## 1. 构建

依赖：C++17、CMake ≥3.16、`libzmq3-dev`；可选 OpenCV（VideoCam/VideoCam_LVI）、海康 MVS（NetCam/NetCam_LVI，库随仓库 `example/*/mvcam` 提供）、ROS1/ROS2（示例自动检测）。

```bash
cd /home/lyy/project/SimpleSensorSync
sudo apt-get install -y libzmq3-dev           # 需要 VideoCam 再加 libopencv-dev
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

顶层 `CMakeLists.txt` 添加 `infinite_sense_core`、`example`、`tools`。CMake 输出决定实际生成哪些目标：

| 目标 | 生成条件 | 可执行文件 |
|---|---|---|
| `infinite_sense_core` | 始终 | `build/infinite_sense_core/libinfinite_sense_core.so` |
| `net_cam` / `net_cam_lvi` | 始终；LVI 需要 OpenCV | `build/example/NetCam/net_cam`、`build/example/NetCam_LVI/net_cam_lvi` |
| `video_cam` / `video_cam_lvi` | `find_package(OpenCV QUIET)` 找到 OpenCV；LVI 需 REQUIRED | `build/example/VideoCam/video_cam`、`build/example/VideoCam_LVI/video_cam_lvi` |
| `custom_cam` | 始终（骨架） | `build/example/CustomCam/custom_cam` |
| `monitor` | 始终 | `build/tools/monitor/monitor` |
| `*_ros` / `*_ros2` | 检测到 catkin / rclcpp | `build/example/<目录>/<项目名>_ros[_2]` |

CMake 无 OpenCV 时不报错，只是不生成对应目标；看到 `rclcpp not found` 就说明 ROS 节点没编译。NetCam 链接仓库自带 `MvCameraControl`，x86_64/aarch64 库自动选择；若运行时找不到 so，检查 RPATH/工作目录。

## 2. 运行示例

```bash
# 从任意目录运行，用绝对或相对 build 路径
./build/example/NetCam/net_cam net     # 网口 192.168.1.188:8888
./build/example/NetCam/net_cam uart    # USB /dev/ttyACM0 @921600
./build/example/NetCam/net_cam         # 无参数也默认 USB /dev/ttyACM0
./build/example/VideoCam/video_cam net
./build/tools/monitor/monitor          # 跑 1 秒后退出，打印 topic 计数
```

**CLI 只接受一个参数**：`uart` 或 `net`（无参数=USB）；不要照旧 wiki 写 `net_cam uart /dev/ttyACM0` 多参数形式。要换串口/IP 就改源码后重编。

`net_cam`/`video_cam` 的 `main` 会：

1. `Synchronizer synchronizer;`
2. `SetUsbLink(...)` 或 `SetNetLink(...)`
3. 构造 `Sensor` 派生对象、设置 `SetParams`、`UseSensor(...)`
4. `synchronizer.Start();` —— 内部先阻塞 2 秒再调用 `sensor->Initialization()`、`sensor->Start()`，同时启动串口/网口收线程
5. `Messenger::GetInstance().SubStruct("imu_1", ...)` 等回调；主线程 `while(true) sleep 100ms`
6. 正常退出时 `synchronizer.Stop();`

示例中的 `Stop()` 永远到不了（无限循环）。真正写程序时加退出条件/信号处理，并在退出前 `Stop()`、释放传感器/串口。

USB 权限问题：`/dev/ttyACM0` 默认可能需 root；临时 `sudo chmod 666 /dev/ttyACM0`，或 `sudo usermod -aG dialout $USER` 后重新登录。板子重启或重插后端口可能变 `/dev/ttyACM1`。同一串口不能被 Studio、cutecom 和 SDK 同时占用。

## 3. 核心 API（`infinite_sense_core/include`）

```cpp
#include "infinite_sense.h"
using namespace infinite_sense;

Synchronizer sync;
sync.SetLogPath("my-log-");                       // 可选；输出 my-log-时间戳.log
sync.SetNetLink("192.168.1.188", 8888);
// 或 sync.SetUsbLink("/dev/ttyACM0", 921600);
auto sensor = std::make_shared<MySensor>();
sensor->SetParams({ {"cam_1", CAM_1}, {"cam_2", CAM_2} });  // 完整映射一次性传
sync.UseSensor(sensor);
sync.Start();                                     // 等待 2 秒后初始化并启动传感器
// ...
sync.Stop();
```

- `Synchronizer` 头文件 `infinite_sense_core/include/infinite_sense.h`：`Start()/Stop()`、`SetLogPath(path)`、`SetUsbLink(serial_dev, baud)`、`SetNetLink(ip, port)`、`UseSensor(shared_ptr<Sensor>)`。`SetUsbLink` 会清掉 net manager；`Start` 同时启动已配置的链路，有 sensor 时先等 2 秒。
- `Sensor` 头文件 `infinite_sense_core/include/sensor.h`：

```cpp
class Sensor {
 public:
  virtual bool Initialization() = 0;
  virtual void Stop() = 0;
  virtual void Start() = 0;
  void Restart();
  void Enable()  { is_running = true; }
  void Disable() { is_running = false; }
  void SetParams(const std::map<std::string, TriggerDevice>& params_in) { params = params_in; }
 private:
  virtual void Receive(void* handle, const std::string& name) = 0;
 protected:
  bool is_running{false};
  std::vector<std::thread> cam_threads{};
  std::map<std::string, TriggerDevice> params{};
};
```

  **`SetParams` 是整体覆盖（`params = params_in`），不是合并**。一次只传一个相机名、调用多次会把前面的映射覆盖掉。多相机要一次构造完整 map：

```cpp
sensor->SetParams({
    {"front_cam", CAM_1},
    {"rear_cam",  CAM_2},
    {"left_cam",  CAM_3},
    {"right_cam", CAM_4},
});
```

  `params` 的 key 必须与 `Receive` 中使用的相机名/发布 topic 一致；否则 `GET_LAST_TRIGGER_STATUS` 找不到映射，时间戳保持未初始化/为 0。
- `config.h`：`ImuData{uint64_t time_stamp_us; float temperature; std::string name; float a[3]; float g[3]; float q[4];}`、`CamData{uint64_t time_stamp_us; std::string name; GMat image;}`、`LaserData`、`GPSData{time_stamp, trigger_time_us, name, data}`；`enum TriggerDevice { IMU_1=0, IMU_2=1, CAM_1=2, CAM_2=3, CAM_3=4, CAM_4=5, LASER=6, GPS=7 }`。
- 时间戳宏（`trigger.h`）：`GET_LAST_TRIGGER_STATUS(device, timestamp)` 返回最近一次该设备触发时间（µs），在 `Receive` 里取；`SET_LAST_TRIGGER_STATUS(...)` 由内部板级数据处理线程调用。
- `Messenger`：单例 `Messenger::GetInstance()`，本地 ZeroMQ `tcp://127.0.0.1:4565`。`Pub(topic, string)`/`PubStruct(topic, data, size)`；`Sub(topic, fn(const std::string&))`/`SubStruct(topic, fn(const void*, size_t))`。每次订阅起一个无限循环线程，回调里不要做长阻塞；topic 名按前缀订阅再过滤。
- 日志：`sync.SetLogPath("my-log-")` 后生成 `my-log-YYYYMMDD-HHMMSS.log`（当前工作目录）；不设置默认不写文件。

## 4. Topic / 数据约定

- 板载 IMU：topic `imu_1`，C++ 用 `SubStruct` 取结构化 `ImuData`；`time_stamp_us` 是同步板时间（µs），不是到达主机的时间。
- 相机：每个相机一个 topic，名字在 `video_config`/MVS 相机 UserID 或 `SetParams` 中定义（例：`cam_1`、`left_cam`、`front_cam`）。`CamData.image` 为 `GMat`。
- GPS：C++ 把 GNGGA/GNRMC 等发布到 `gps`（具体字段按示例/当前 `data.h`）。
- 本地所有 topic 都在 `tcp://127.0.0.1:4565`；用 `build/tools/monitor/monitor` 看 1 秒内的计数，或用任意外部 ZMQ SUB 客户端监听。
- Python 侧也可作为订阅者/发布者；topic 名与 C++ 共用的只有协议约定，两个进程不要同时抢占同一个串口。

## 5. 示例与自定义 Sensor

### NetCam / NetCam_LVI（海康 MVS）

`MvCam` 打开网口工业相机，按相机 UserID 或 `cam_N` 命名；网口相机需外部触发模式。`NetCam/main.cpp` 只有一路 camera map；`NetCam_LVI` 用于 FAST-LIVO，相机必须设 10Hz，并配合修改版 Livox 驱动（官方驱动不能直接用）。

### VideoCam / VideoCam_LVI（USB/OpenCV）

把 `main.cpp` 顶部 `video_config` 的 `{名称, 设备ID}` 改成实际相机；`device_id=-1` 表示不用该路。构造 `VideoCam(cam_list)` 后按名称设置 `SetParams`。**默认示例逐个调用 `SetParams`，只保留最后一个相机映射**；修法是一次传入全部 map（见上节）。

### CustomCam（自定义传感器骨架）

`example/CustomCam/cus_cam.*` + `main.cpp` 展示最小派生类，但当前实现**不能直接工作**：

- `Start()` 只启动 `"cam_1"`，没有为 `SetParams` 中其他名字起线程；
- `Start()` 没调用 `Enable()`/设 `is_running=true`，`Receive` 的 `while(is_running)` 会立刻退出；
- `Receive` 忽略传入的 `name`，发布固定 `"cam_1"`；
- `main` 的配置里虽然加了 `cam_2` 映射，也没有对应采集。

自己实现时的最小模式（`using namespace infinite_sense;` 后宏才能展开）：

```cpp
using namespace infinite_sense;

class MySensor final : public Sensor {
 public:
  explicit MySensor(std::vector<std::string> names) : names_(std::move(names)) {}
  bool Initialization() override { return true; }
  void Start() override {
    Enable();                                  // 必须先 true，否则 Receive 立即退出
    for (const auto& n : names_)
      cam_threads.emplace_back(&MySensor::Receive, this, nullptr, n);
  }
  void Stop() override {
    Disable();
    for (auto& t : cam_threads) if (t.joinable()) t.join();
    cam_threads.clear();
  }
 private:
  void Receive(void*, const std::string& name) override {
    auto& m = Messenger::GetInstance();
    while (is_running) {
      CamData d; d.name = name;
      auto it = params.find(name);
      uint64_t ts = 0;
      if (it != params.end() && GET_LAST_TRIGGER_STATUS(it->second, ts))
        d.time_stamp_us = ts;
      // 采集/填充 d.image（GMat），不要用主机当前时间替代触发时间
      // m.PubStruct(name, &d, sizeof(d));
      std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
  }
  std::vector<std::string> names_;
};
```

实际相机的数据获取、格式转换与 SDK 生命周期在你的 `Initialization`/`Stop` 中处理；发布后 Python 侧 `Messenger.sub` 回调收到 `(bytes, size)`。注意 `PubStruct` 发送的是内存布局（含 `std::string` 成员，只适合同构上位机，不要跨语言/网络直接解析）。

### 日志

`sync.SetLogPath("my-log-");` 可设日志前缀，文件生成在运行目录，名字带日期时间；文档中的 `SetLogPath` 也可配置日志等级（INFO/WARNING/ERROR/FATAL）。应用启动后查看 `ls my-log-*.log`。

## 6. ROS / ROS2

- `main_ros.cpp`、`main_ros2.cpp` 和顶层 CMake 的自动检测只在 ROS 环境就绪时生成目标；ROS2 目标在 build 下对应 `build/example/<目录>/<project>_ros2`（例如 `build/example/NetCam/net_cam_ros2`）。
- ROS 示例配置多了 `type`（0 串口、1 网口）、`imu_name`（默认 `imu_1`）等字段，修改后重编。
- ROS 发布 IMU 为 `sensor_msgs/Imu`（时间戳转 ns = µs × 1000），相机为图像 topic（`image_transport`/`cv_bridge`）。启动前自行 `source /opt/ros/<distro>/setup.bash`。
- 也可以把 `infinite_sense` 写入 ROS 包并使用 `package.xml` 构建；本仓库顶层 CMake 已验证可直接编译（找到 ROS 包时）。LVI 目标与相应驱动修改按 wiki/官网说明。

## 7. 验证与排错入口

```bash
./build/example/NetCam/net_cam net   # 看 IMU 行与时间戳
./build/tools/monitor/monitor        # 统计各 topic 1 秒计数
```

- 打印出大量 `time_stamp_us`、加速度/角速度：板子→主机链路 OK。
- 只有 `imu_1` 没有相机：先查相机的触发模式/名称/`SetParams`（覆盖问题），不是 SDK 队列问题。
- 程序启动即退出或崩溃：检查 OpenCV/相机权限、`CustomCam` 骨架 bug、串口被占用、root 权限。
- 编译缺 ZeroMQ：安装 `libzmq3-dev` 后重新创建 build 目录；缺 OpenCV 时 `video_cam` 不会生成（`rclcpp not found` 只是跳过 ROS）。

更细的症状排查见 `troubleshooting.md`。
