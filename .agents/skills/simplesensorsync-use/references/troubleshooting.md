# 排障：从现象定位到修复

按“先板子后主机、先链路后数据”的顺序查。不要先改 SDK：90% 问题是配置键、触发模式、串口占用或 IP。

## 1. 编译/依赖

| 现象 | 检查/修复 |
|---|---|
| CMake 报找不到 ZeroMQ | `sudo apt-get install libzmq3-dev`；删掉 `build` 重新 configure |
| `video_cam` 目标不存在 | CMake 没找到 OpenCV（`find_package(OpenCV QUIET)`）；装 `libopencv-dev` 后重新 configure |
| `rclcpp not found`/`catkin not found` | ROS 示例未编译，正常跳过；需要 ROS 就 source 对应 ROS 环境后重新 configure |
| 运行时报 `error while loading shared libraries: libinfinite_sense_core.so` | 用仓库 build 路径运行示例，或 `export LD_LIBRARY_PATH=$PWD/build/infinite_sense_core:$LD_LIBRARY_PATH`；示例 RPATH 设为 `$ORIGIN`，确保 so 在可执行文件同目录或正常安装 |
| 缺海康 `libMvCameraControl.so` | 检查 `example/NetCam/mvcam` 架构目录与系统是否匹配（x86_64/aarch64），并设置 `LD_LIBRARY_PATH` 指向对应 lib |

## 2. 烧录/启动

- **进不了 RP1-RP2**：按住 BOOT 再插 Type-C，松手；换能传数据的线；先拔掉 12V 电源，只留 USB。
- **复制 UF2 后没反应**：等 U 盘自动弹出/弹出后再断电重启；确认文件不是 0 字节，选对固件（V4-2027 与 2026 文件名不同）；LED 应在约 5 秒后恢复闪烁。
- **刷 2027 后行为回到默认**：正常现象，旧配置键不被识别；重新下发 2027 配置。
- **恢复出厂后 IP/波特率变了**：默认回到 192.168.1.188:8888、频率 10Hz；重新配置。

## 3. 配置无效

1. 先确认固件代际：2027 回读 `{"f":"cfg","action":"load"}`，看返回键名；用错代际的键会被静默忽略。
2. 串口是否存在多个 `/dev/ttyACM*`：板子重启会换号；`ls /dev/ttyACM* /dev/ttyUSB*` 或 `dmesg | tail`。
3. 是否被别的程序占用：Studio、cutecom、旧 SDK 进程、另一个终端；`lsof /dev/ttyACM0` 查占用。
4. 频率必须是整数；小数/超上限/非法 IP 掩码会被拒。看串口是否回 `f=log, l=WARNING` 帧；2027 用回读验证最终值。
5. 改完要等板子重启完成（LED 变暗→约 5s→恢复）再看效果；LED 频率与 `hz_*` 对照。

## 4. 完全没数据

按链路逐层查：

1. **供电/接线**：12V 输入、共地；网口不供电。触发 LED 是否闪（说明固件已在跑）。
2. **USB 串口**：`ls -l /dev/ttyACM*`；`sudo chmod 666 /dev/ttyACM0`；921600 8N1；`cat /dev/ttyACM0 | head` 应看到 JSON 行（含 `f` 字段）。
3. **网口**：`ip addr` 主机有 192.168.1.x/24；`ping 192.168.1.188`；网口灯亮；插网线后**重启板子**；SDK 用 `SetNetLink("192.168.1.188", 8888)`；Wireshark 看 UDP 8888。
4. **配置**：`gps_enable`/`imu_enable` 是否为 true；所有 hz 是否误设 0；`pps_enable` 等。
5. **启动顺序**：先跑 SDK/Studio 建立链路，板子启动后约 2 秒初始化传感器，再等数据；板子 `boot_delay` 默认 5 秒。
6. **主机防火墙/路由/Docker 网桥**：UDP 8888 是否被拦截；多网卡时路由是否走对；有线直连时不要让 DHCP 把板子网段抢走。
7. **本地 ZeroMQ**：`[ERROR] Net initialization error` 常见原因是已有进程 bind 4565（C++ SDK 与 Python 互抢），或端口被占；关掉另一个进程再跑。`ss -ltnp | grep 4565`。

## 5. 只有 IMU，没有相机

- 相机必须设成**外部触发/硬件触发**、触发源为触发口、曝光合理；只看相机自带软件（MVS）帧率是否等于 `hz_cam_*`，这一步不需要 SDK。
- 触发线接 `CAM_TRIGGER` + `GND`；确认电压/触发电平匹配（1.8V 相机不要直连 3.3V）。
- C++ 示例多个相机时检查 **`SetParams` 覆盖 bug**：多次调用只保留最后一个映射，导致其他相机拿不到 `GET_LAST_TRIGGER_STATUS` 时间戳或找不到 name。一次传完整 map。
- 相机名不一致：`VideoCam` 用 `device_id` 对应 `/dev/video*`；OpenCV `cap.open(id)` 可能因权限或占用失败（看 `[OpenCVCam] Failed to open camera`）；MVS 相机 topic 名来自 UserID 或 `cam_N`，与 `SetParams`/订阅名必须一致。
- 没有 OpenCV 时 `video_cam` 根本没编译；NetCam 需要 MVS 实际相机和网口；`NetCam_LVI`/`VideoCam_LVI` 要求 10Hz 触发 + LVI 修改版驱动。
- 订阅回调里只打印 size 不等于数据错误；用 `SubStruct` 按 `CamData` 结构解析，或看 monitor topic 计数。

## 6. 频率不对

- 板子输出：`hz_cam_*` 是触发频率，不是相机实际帧率；相机曝光时间/传输带宽会限制帧率。相机软件显示帧率低于设定，查曝光/带宽/丢包。
- 2027 上限 500Hz；2026 文档建议 ≤100Hz（保守）；相机触发频率设过高可能超出相机/雷达支持。
- 占空比过高会让周期内无低电平，触发消失：保证高电平 < 周期，并满足相机最小脉宽；2027 看 `duty_*` 百分比。
- 触发 LED 频率与设定一致说明板子输出正常；不一致说明配置没生效/固件代际不对。
- IMU 触发（`hz_imu_2`）只影响**外接** IMU；板载 IMU 是内部采样（2026-09 后 200Hz 航姿），不要把两者混淆。
- 触发状态帧每 1ms 汇总；>500Hz 不可分辨。`t` 帧频率与各传感器触发是概念不同；每拍 `s` 位表示该拍谁触发。

## 7. 时间戳不对/不同步

- **时间戳是 µs**：不是 ms，也不是 ns；转 ROS 乘 1000。Python `time_stamp_us`、C++ `time_stamp_us` 同单位。
- **不要用主机接收时间**：相机/IMU 时间戳应来自 `GET_LAST_TRIGGER_STATUS`/触发脉冲；用主机 `time.time()` 代替会引入协议/传输延迟。
- **PTP 是否运行**：板子只在上位机（C++ SDK/Python）运行并持续交换 `a`/`b` 后对齐主机 UTC。不跑 SDK 时 `t` 可能是上电开始的本地微秒，不是 Unix 时间。确认日志/抓包有 `{"f":"a"...}`/`{"f":"b"...}`；Python 每 10ms 发一次，C++ 同理。首次收敛需要时间，GPS PPS 前 10 个脉冲只用于收敛。
- **网口/串口延迟**：USB CDC 精度低于网口；需要高精度/高频计时用网口。设备端到主机还可能有队列，要求实时请用高频网络/降低负载。
- **状态位解释**：bit6/7 在 SDK 中叫 LASER/GPS，但 2027 文档是 PPS 输出上升沿/RTK PPS 输入；按原始位定义核对。`t`/`imu` 的 `t`、`c` 要同拍匹配。
- **2027 不要填 xtal_diff**：已删除，自动跟随 GPS PPS；2026 才需要手工修。2027 刚烧完没重新配置也会走默认。
- **GPS/雷达**：PPS 输入灯必须 1Hz；`gps_time_sync` 是额外对时，不是 GPS 数据开关；雷达同步必须运行 SDK；速腾需 TTL→RS232/485 转换。

## 8. Python CLI/SDK 专属

| 现象 | 原因/修复 |
|---|---|
| 启动报 `No module named infinite_sense_core` | 必须在 `python/` 目录运行，或把 `python/` 加入 `PYTHONPATH`；依赖装到当前使用的 Python 环境（`uv sync` 或 venv + pip） |
| 安装/启动方式不对 | 当前仓库没有 `gui_main.py` 和 PyQt 依赖；用 `cd python && uv sync && uv run python main.py`。依赖为 `numpy>=2.2.6`、`pyserial>=3.5`、`pyzmq>=27.0.1`，没有 `requirements.txt` |
| 连接后收不到数据 | `python/main.py:25` 写的是错误 IP `192.168.192.188`，应为 `192.168.1.188`（或改用 `set_usb_link`）；串口波特率必须 **921600**；配置 INFO 日志；关掉 C++ SDK/其他占用串口或 4565 的程序 |
| GPS 一出现就报 `TypeError: Messenger.pub() missing ...` | `python/infinite_sense_core/data.py:117` 应为 `Messenger.get_instance().pub(...)`；Python 只处理 `GNGGA`；没修就配置 `gps_enable:false` 或换 C++ |
| 网口模式收了几帧后停住 | 同上，GPS GGA 帧异常可能终止 `NetManager.receive` 线程；修 data.py 或关 GPS |
| 报 `Address already in use`/Net initialization error | 同一主机已有 C++ 或 Python Messenger bind 了 `tcp://127.0.0.1:4565`；只保留一个发布进程。外部监听（含 `tools/monitor`）用 connect，别 bind |
| 触发回调卡死 | `TriggerProcessor` 在持锁时调用用户回调；回调里不要调用 `add_callback/remove_callback/get_device_stats`，把事件放到队列/其他线程处理 |
| 只有 `imu_1`，没有 `cam_1` | Python 不采集相机；`main.py` 订阅 `cam_1` 只是演示。相机数据用 C++ Sensor/其他发布者 |
| 退出卡住 | `stop()` 通过标志停 NetManager/UsbManager 线程，串口读超时 1 秒；`Messenger` 订阅线程是 daemon。`Ctrl+C` 后确认进程退出再重启 |
| 找不到 GUI 配置文件 | 当前代码没有 GUI、没有 `~/.config/.../config.json` 持久化；改脚本或自己保存参数 |

## 9. 文档/源码不一致清单（避免被旧文档带偏）

1. 旧 wiki 的 netlify 配置工具已过时，改用官网 Studio `?fw=2027`（Chrome/Edge）。
2. wiki 的 Python 说明仍写 PyQt GUI、`gui_main.py`、`requirements.txt`、`config.json`，均与现状不符：当前只有 CLI/SDK，无 GUI、无 `requirements.txt`、无配置文件持久化；依赖在 `python/pyproject.toml`。
3. wiki 示例命令 `./net_cam uart /dev/ttyACM0` 与源码参数解析不符：只接受 `uart`/`net` 单个参数（或直接改代码）。
4. 例程多相机逐个调用 `SetParams` 与 `params = params_in` 覆盖矛盾；CustomCam 示例缺 `Enable()`/多线程，是骨架。
5. 2027 配置键与 2026 不同；旧文案的 `hz_imu_2` 等频率建议/“20Hz 50%=50ms”示例存在笔误。
6. `python/main.py:25` IP 拼写错；`data.py:117` Messenger 调用错（抛 `TypeError`，不是 `AttributeError`）。
7. `tools/monitor/monitor` 只采样 1 秒后退出，不是常驻；topic 计数 = 1 秒内消息数。

## 10. 最小定位命令速查

```bash
# 版本/接口
lsusb | grep -i rpi || true
ls -l /dev/ttyACM* /dev/ttyUSB* 2>/dev/null
python3 .agents/skills/simplesensorsync-use/scripts/check_env.py

# 固件/配置
python3 .agents/skills/simplesensorsync-use/scripts/board_config.py read --port /dev/ttyACM0

# 网络
ip addr
ping -c 3 192.168.1.188
ss -lunp | grep 8888 || true
ss -ltnp | grep 4565 || true

# 编译/运行
cmake -S . -B build && cmake --build build -j
./build/example/NetCam/net_cam net
./build/tools/monitor/monitor
```
