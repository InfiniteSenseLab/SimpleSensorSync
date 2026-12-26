# 协议、时间基准与同步机制（以 V4-2027 为主）

串口（Type-C，USB CDC）与网口（UDP）共用同一套报文：**每行一条 JSON，`f` 字段是帧类型**。解析失败只丢弃该帧，不影响其他功能。2027 与 2026 除配置/触发参数外，`cfg/log/GNSS/t/imu` 帧字段含义基本相同。

## 1. 帧类型总览

| `f` | 方向 | 用途 |
|---|---|---|
| `cfg` | 双向 | 配置：带 `action:"load"` 是回读；不带是写入（保存并重启） |
| `log` | 板 → 主机 | 日志/校验告警 |
| `a` / `b` | 双向 | PTP 粗对时 |
| `GNGGA` / `GPRMC` / `GNRMC` / `PTNTA` | 板 → 主机 | GNSS 原始语句 |
| `t` | 板 → 主机 | 每一拍的触发状态（8 位掩码 + 节拍计数） |
| `imu` | 板 → 主机 | 该拍有 IMU 采样时的六轴数据 + 四元数 |

## 2. `cfg` 配置帧

```json
{"f":"cfg","action":"load"}
```

- 回读：返回 EEPROM 中的配置，不保存、不重启。
- 写入：去掉 `action`，整帧/部分键写入 EEPROM → 回读确认 → 立即重启。
- EEPROM 中存的是一条以 `\0` 结尾的 JSON 字符串；没写过的键走编译期默认值。
- 非法值不写入，返回 `f=log, l=WARNING`；未知键不改其他参数。完整键表见 `firmware.md`。

## 3. `log` 日志帧

| 字段 | 含义 |
|---|---|
| `t` | 板卡时间戳（µs；PTP 生效后为对时后的时钟） |
| `l` | 级别：`INFO` / `WARNING` / `ERROR` |
| `msg` | 文本 |

示例告警：`Cam1 hz must be an integer (got 7.5), keep 10`。SDK/Python 当前不解析它（Python `process_log_data` 为空实现）；直接看串口日志或抓包即可。

## 4. PTP 粗对时（`a`/`b`，2027 新增）

不用额外接线，主机和板子通过同一条串口/网口交换两帧，把两边时间对齐到**毫秒级以内**（GPS PPS 在时可到 µs 级）。SDK 运行后自动持续执行；也可在 Studio 点“对时”看往返延时和时钟偏差。

按 2027 文档与 Python SDK 的实际实现：

1. 主机 → 板：`{"f":"a","a":<主机发送时刻 µs>}`。
2. 板立即回两帧：`{"f":"b","a":<板本地时间>}`，再发 `{"f":"a",<同一时间>}`，同时把状态引脚拉低便于示波器观察。
3. 主机回填 `{"f":"b","a":<delay>,"b":<offset>}`。
4. 板卡用两点算出偏移，写入 `ptp_config.time_offset` / `time_delay` 并置 `enable=true`；此后所有对外时间戳都来自对齐后的时钟（读写原子，不会读到半个新值）。

Python `ptp.py` 用 `t1/t2/t3/t4` 计算：
`delay = ((t4 - t3) + (t2 - t1)) / 2`，`offset = ((t2 - t1) - (t4 - t3)) / 2`（整除到 µs），并每 10ms 发一次 `a`。C++ 也有对应 `ptp.cpp`。要理解或重写主机侧时参照这些实现；正常使用不用自己拼帧。

## 5. GNSS 帧

板子把 GPS 模块的 NMEA 语句原样转发为 JSON，带板卡时间戳：

| 字段 | 含义 |
|---|---|
| `f` | 语句名：`GNGGA` / `GPRMC` / `GNRMC` / `PTNTA` |
| `g` | 仅 `GNGGA` 有：本条 GGA 之前是否已收到 PPS（`true` 表示这一秒有秒脉冲） |
| `t` | 板卡时间戳（µs） |
| `d` | 原始 NMEA 语句全文 |
| `pps` | 最近一次 PPS 的时间戳（µs） |

`gps_enable=false` 时不读串口、不产生这些帧。空写（发送端没收到新字节）时每轮最多处理 8 条语句，串口读超时 5ms（默认 1000ms 会把授时报文推迟近一秒）。`gps_time_sync=true` 会额外用报文 UTC 给系统对时（有 PPS 时 µs 级），和 `gps_enable` 独立，手动对时期间忽略。

Python SDK 目前只识别 `f=="GNGGA"`，且 `data.py:117` 用错 `Messenger.pub` 会在收到 GGA 时抛 `TypeError`（见 `python-sdk.md`）；C++ SDK 会把 `GNGGA`/`GNRMC` 转成 `gps` topic（具体格式按示例订阅打印）。

## 6. 触发状态帧 `t` 与 `imu` 帧

每一拍先发一帧 `t`；该拍带 IMU 位（bit0）且 `imu_enable` 为真时，再补一帧 `imu`：

```json
{"f":"t","s":5,"t":11325745,"c":12}
{"f":"imu","t":11325745,"c":12,"d":[ax,ay,az,gx,gy,gz,temp],"q":[w,x,y,z]}
```

- `t`：该拍时间戳，微秒。
- `s`：8 位状态掩码（位定义见下表）。
- `c`：节拍计数；和 `t` 一起用于对齐多传感器数据。
- `imu.d`：加速度 x/y/z、角速度 x/y/z、温度（7 个数）；`q`：融合四元数 `[w,x,y,z]`；与对应 `t` 的 `t`、`c` 相同。

| 位 | 含义（2027 文档） | SDK 中的设备名（Python `TriggerProcessor`） |
|---|---|---|
| bit0 | 本位有板载 IMU 采样 | `IMU_1` |
| bit1 | 外接 IMU（IMU2）触发 | `IMU_2` |
| bit2–5 | 相机 1–4 触发 | `CAM_1`..`CAM_4` |
| bit6 | PPS 输出上升沿 | `LASER` |
| bit7 | RTK 的 PPS 输入到达 | `GPS` |

注意 SDK 侧的分组名与 2027 文档逐位含义有差异（例如 bit6/7 在 Python 里叫 LASER/GPS），**自己解析原始帧时以位定义为准**。相机/IMU 数据使用触发时刻（`GET_LAST_TRIGGER_STATUS`）作为时间戳，而不是收到数据的主机时刻；转 ROS 时乘 1000 变 ns。

## 7. 时钟模型与驯服

- 板内有 **1ms 节拍基准**，所有触发时刻由它推算，时间戳精度到 µs；频率上限 500Hz（周期 2ms）也是因为每 1ms 汇总一拍触发状态。
- 收到 RTK 秒脉冲时记录到达时刻，对 1 秒间隔做平滑；间隔落在 **998–1002ms** 之外（失锁、重启）的样本直接丢弃。
- 前 **10 个** 秒脉冲只用于收敛，不施加修正；之后得到稳定速率修正量，同时作用于时间戳和触发周期重算，长期运行不累积漂移；因此 2027 不需要手工 `xtal_diff`（2026 才有）。
- 主机 UTC 通过 PTP 粗对时注入；GPS/RTK 只驯服时钟速率/绝对时间基准。要使时间戳对齐到主机 UTC，保持 SDK/Python 在运行。PTP 生效前 `t` 是板子本地时钟，可能只是上电后的微秒数，不能直接当成 Unix 时间。

## 8. 触发输出

- 5 路触发通道（CAM1–4 + 外接 IMU）各自由硬件定时单元生成，互不影响；`duty_pps` 驱动 PPS 输出，不占这 5 路。
- 频率 0–500Hz 整数；占空比 0.1–100%，硬件用 1–1000 千分比直接计数（0 关闭）；**上升沿有效**。
- 频率/占空比在硬件里直接以周期计数表示，不做单位往返换算：50% @10Hz = 50ms 脉宽，10% @1Hz = 100ms 脉宽。
- 注意相机/IMU 的最小触发脉宽和触发周期必须大于高电平宽度。

## 9. 网络上报

- 链路就绪时走 UDP，否则自动退回 USB 串口（同一套报文，行为一致）。
- UDP 目标优先用**上一次收到数据的来源**（单播回给主机）；上电还没收到过包时使用广播地址 `ip | ~mask`，端口用配置里的 `port`（早期版本会发到 `0.0.0.0:0`，表现为上电看不到数据）。
- `subnet` 真正作为 `Ethernet.begin()` 参数生效，改掩码会改变广播地址。
- 主机侧 Python/C++ SDK 的 NetManager 会先向板子发包建立来源地址，板子随后回包。

## 10. 与 V4-2026 的差异

| 项 | V4-2026 | V4-2027 |
|---|---|---|
| 触发参数 | 频率 + 脉宽（ms，`cam1_ms` 等） | 频率 + 占空比（%，`duty_cam_1` 等），按周期计数生成 |
| 时钟 | 手工 `xtal_diff` 晶振修正 | 跟随 GPS/RTK 秒脉冲自动驯服，删除 `xtal_diff` |
| 配置键 | `cam1_ms` / `uart_*_baud_rate` / `use_gps` 等 | `duty_cam_1` / `typc` / `gps_enable` 等 |
| 对时 | 无 PTP | PTP 粗对时（`a`/`b`） |
| 其他帧 | `cfg` / `log` / GNSS / `t` / `imu` | 同上，字段含义不变 |

2027 是预览固件，功能在变化；以仓库 `firmware/FIRMWARE_2027_Preview.uf2` 与官网 2027 文档为准。

## 11. 数据流（SDK 内部）

`同步板 → (USB CDC / UDP) → NetManager/UsbManager → 逐行 JSON 解析 → PTP 处理 + process_trigger_data/imu/gps/log → TriggerProcessor 回调 + Messenger 本地 ZeroMQ (tcp://127.0.0.1:4565) → Sub/SubStruct 消费者`。

- `imu` 帧 → Python `imu_1` (JSON) / C++ `ImuData` struct，topic 均为 `imu_1`。
- 相机由各 `Sensor` 派生类发布到自定义 topic（与相机名称相同），不是板子直接发的帧；接入方法见 `sensor-integration.md`。
- 所有发布/订阅在同一主机上通过 `tcp://127.0.0.1:4565` 完成；`tools/monitor/monitor` 就是订阅该端口统计 1 秒。

## 12. 调试/抓包

- USB：任意串口助手 921600 8N1，或 `python3 .agents/skills/simplesensorsync-use/scripts/board_config.py read`；发完 `cfg` 后能看到 `t` 与 `imu` 行。
- 网口：Wireshark 看 UDP 8888，或直接跑 SDK；板子单向回包到最近来源的源端口。
- 验证 PTP：对比板卡 `t` 与主机 `time.time()*1e6`；不运行主机对时时差可很大（板子只有上电时钟）。
- 调试 GPS 帧：确认 `f` 值为 `GNGGA`/`GPRMC`/`GNRMC`/`PTNTA` 之一（不同模块输出的语句集合可能不同）。
