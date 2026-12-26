# 固件、烧录与板卡配置

适用于 V4 / V3 / MINI。**先确认固件代际再改配置**：V4-2027 预览固件和 V4-2026 及更早固件的配置键名不同，混用会静默失效。

## 1. 确认板子是哪一代

2027 固件（`firmware/FIRMWARE_2027_Preview.uf2`，new_core_rtk_v1.1）打开串口或网口后发送：

```json
{"f":"cfg","action":"load"}
```

- 返回里有 `duty_cam_1`、`typc`、`boot_delay` 等键 → **V4-2027**，看本文第 2 节。
- 返回里有 `cam1_ms`、`uart_0_baud_rate`、`use_gps` 等键 → **V4-2026 或更早**，看第 3 节。
- 2027 的 `action:"load"` 只回读，不写入 EEPROM，也不重启。它在当前硬件上才保证可用；老固件不一定支持。

官方最新文档：<https://infinitesenselab.github.io/products/simplesensorsync/index.html>（固件与配置页 `docs.html?doc=firmware-v4-2027`，协议页 `docs.html?doc=protocol-v4-2027`）。仓库内同源的文本也在 wiki 仓库，但以 2027 文档和源码为准。

## 2. 烧录固件（两代方法相同）

1. 按住 BOOT 不放，用 Type-C 线把同步板连到电脑，再松开 BOOT。
2. 成功进入下载模式：LED 全亮，电脑出现名为 `RP1-RP2` 的 U 盘，内有 `INDEX.HTM`、`INFO_UF2.TXT`。
3. 把 `.uf2` 文件复制进该 U 盘。复制完成后 U 盘自动弹出，固件写入完成。
4. 约 5 秒后 LED 开始工作；相机触发灯按设定频率闪，PPS 灯 1Hz 闪。

固件选择：

- 最新 2027 预览：`firmware/FIRMWARE_2027_Preview.uf2`（README 推荐；2027 功能只在刷了此固件的 V4 上生效）。
- 2026 正式系列：`firmware/SDK2_FIRMWARE_2026-09-16.uf2`（firmware 目录按日期命名，取最新需要的）。
- 需要恢复出厂/清理 EEPROM 时见第 4 节。

**刷完 2027 必须重新下发配置**：EEPROM 里存的是旧固件的键名，2027 不认识旧键，也不会改它们，启动时会全部走默认值。同理，刷回 2026 后要用 2026 的键重新配。

## 3. V4-2027 配置

推荐用网页 Studio（Chrome/Edge，需要串口权限）：

<https://infinitesenselab.github.io/products/simplesensorsync/studio.html?fw=2027>

流程：连接串口 → 点“读取” → 修改 → 点“写入”。工具可导入/导出 JSON。也可用任意串口助手（如 `cutecom`），每行一条 JSON，以 `\n` 结尾，发送后板子保存、回读、立即重启。

### 3.1 配置帧语义

- 回读：`{"f":"cfg","action":"load"}` → 返回 EEPROM 中已存的配置。
- 写入：`{"f":"cfg", ...}`（不要带 `action`）→ 整帧/部分键写入 EEPROM → 回读确认 → 立即重启。
- **部分写入**：没出现的键保持原值（例如只改相机频率，不必每次发全量）。未知键被忽略，不会覆盖其他值。
- 非法值**不会写入**，而是回一条 WARNING 日志帧（`f=log`），写明原因并保留原值，例如 `Cam1 hz must be an integer (got 7.5), keep 10`。
- 重启时 LED 变暗、串口断开，约 5 秒后恢复；端口号可能从 `/dev/ttyACM0` 变成 `/dev/ttyACM1`。
- 配置前关闭所有占用串口的程序（Studio、cutecom、SDK、其他终端）。

### 3.2 默认全量配置

内容见 [`assets/config-2027-defaults.json`](../assets/config-2027-defaults.json)（也可直接复制）：

```json
{"f":"cfg","port":8888,"ip":[192,168,1,188],"subnet":[255,255,255,0],"hz_cam_1":10,"hz_cam_2":10,"hz_cam_3":10,"hz_cam_4":10,"hz_imu_2":10,"duty_cam_1":50,"duty_cam_2":50,"duty_cam_3":50,"duty_cam_4":50,"duty_imu_2":50,"duty_pps":10,"typc":921600,"lidar":9600,"gps":115200,"gps_enable":true,"gps_time_sync":false,"pps_enable":true,"imu_enable":true,"pps_mid360":true,"boot_delay":5}
```

### 3.3 键含义与范围

| 键 | 默认 | 范围/含义 |
|---|---|---|
| `ip` | `[192,168,1,188]` | 静态 IP，每段 0–255；某段越界则整组丢弃 |
| `subnet` | `[255,255,255,0]` | 连续且非 0 的掩码 |
| `port` | 8888 | UDP 监听/上报端口，1–65535 |
| `hz_cam_1`..`hz_cam_4` | 10 | 相机触发频率，整数 0–500Hz；0 关闭；>500 压到 500；小数被拒 |
| `hz_imu_2` | 10 | 外接 IMU 触发频率，整数 0–500Hz，0 关闭 |
| `duty_cam_1`..`duty_cam_4` | 50 | 触发高电平占空比 0.1–100%，支持一位小数，0 关闭 |
| `duty_imu_2` | 50 | 外接 IMU 触发占空比，规则同上 |
| `duty_pps` | 10 | PPS 输出占空比 0.1–100%；10% @1Hz = 100ms |
| `typc` | 921600 | Type-C 虚拟串口配置/调试波特率，正整数 |
| `lidar` | 9600 | 雷达口波特率，正整数 |
| `gps` | 115200 | GPS/RTK 口波特率，正整数 |
| `gps_enable` | true | 是否读取并上报 GPS/RTK 定位数据 |
| `gps_time_sync` | false | 用 GNSS 报文 UTC 给系统对时（有 PPS 时 µs 级）；与 `gps_enable` 独立；手动 PTP 期间忽略 |
| `pps_enable` | true | 是否把 GPS 秒脉冲授时报文转发给雷达 |
| `imu_enable` | true | 是否上报板载 IMU 采样 |
| `pps_mid360` | true | 授时报文用 MID360 格式；false 为通用格式 |
| `boot_delay` | 5 | 上电后延时启动秒数，整数 ≥0 |

物理口对应：`typc` = Type-C（配置/调试；无网线时数据也走这里）；`lidar` = 雷达口（`pps_enable` 时 GPRMC 也从这里发）；`gps` = GPS/RTK 口（读定位和 PPS 输入）。

### 3.4 计算与限制

- 占空比 = 高电平时间 ÷ 触发周期；50% @10Hz = 50ms，10% @1Hz = 100ms。**触发都是上升沿有效**。网页文档里“20Hz 50% = 50ms”是笔误，按定义应是 25ms；以实测/LED/示波器为准。
- 1ms 节拍基准、时间戳 µs；500Hz（周期 2ms）是上限，因为触发状态每 1ms 汇总一次。
- 5 路触发（4 相机 + 外接 IMU）由硬件定时器独立生成；PPS 单独一路，不占这 5 路。

### 3.5 常用局部修改示例

```json
{"f":"cfg","hz_cam_1":20,"hz_cam_2":20,"hz_cam_3":20,"hz_cam_4":20}
{"f":"cfg","duty_pps":5}
{"f":"cfg","ip":[192,168,1,100],"subnet":[255,255,255,0]}
```

注意 IP 必须是整数数组（如 `[192,168,1,100]`），写成字符串或小数会被拒绝。

### 3.6 命令行快捷方式

技能内脚本 `scripts/board_config.py` 用 pyserial 封装了上面两种情况（默认 921600，自动搜索串口；板子重启导致端口变化时按提示重新读）：

```bash
python3 .agents/skills/simplesensorsync-use/scripts/board_config.py read  --port /dev/ttyACM0
python3 .agents/skills/simplesensorsync-use/scripts/board_config.py write --port /dev/ttyACM0 --json '{"f":"cfg","hz_cam_1":20}'
python3 .agents/skills/simplesensorsync-use/scripts/board_config.py write --file .agents/skills/simplesensorsync-use/assets/config-2027-defaults.json
```

脚本只在发送前做 JSON 语法检查，参数合法性由板子校验。

### 3.7 对时（PTP）

2027 新增粗对时：主机和板子通过同一条串口/网口交换 a/b 两帧，把时间轴对齐到毫秒级以内，不需要额外接线。Studio 里的“对时”按钮走完整流程并显示往返延时/时钟偏差；SDK（C++/Python）启动后会持续对时。板子时钟还会跟随 GPS/RTK PPS 自动驯服，不用手工填晶振偏差（2027 已删除 `xtal_diff`）。

## 4. 恢复出厂

- **V4（2027）**：把 `firmware/SDK2_FIRMWARE_FACTORY_RESET.uf2` 刷入，清掉旧配置为默认值；再刷入正常固件（如 `FIRMWARE_2027_Preview.uf2`），然后重新下发配置。
- **V4（2026 及更早）/ V3 / MINI**：旧的恢复流程是刷 `SDK2_FIRMWARE_FACTORY_RESET.uf2`（V4）或 `SDK2_FIRMWARE_FACTORY_RESET_ONLY_FOR_MINI.uf2`（V3/MINI），再刷正常固件；V3/MINI 还需发送带 `"version":300` 的配置。若不确定，优先查对应固件日期的文档。

恢复出厂后 IP 回到 `192.168.1.188`，触发频率回到默认（10Hz），GPS/雷达使能也回到默认，记得重新配。

## 5. V4-2026 及更早配置（对照用）

老固件的配置方式相同（一行 JSON 发送，板子重启），但没有 2027 的 `action:"load"` 回读和部分写语义保证；以固件日期对应的文档为准。典型全量：

```json
{"f":"cfg","port":8888,"ip":[192,168,1,188],"subnet":[255,255,255,0],"hz_cam_1":10,"hz_cam_2":10,"hz_cam_3":10,"hz_cam_4":10,"hz_imu_2":10,"xtal_diff":0,"uart_0_baud_rate":921600,"uart_1_baud_rate":9600,"uart_2_baud_rate":115200,"use_gps":true,"use_pps":true,"version":400}
```

模板另存为 [`assets/config-2026-example.json`](../assets/config-2026-example.json)。V3/MINI 把 `"version":400` 改成 `"version":300`。部分键：

| 键 | 含义 |
|---|---|
| `hz_cam_1..4`, `hz_imu_2` | 触发频率（Hz）；2026 文档对上限描述不一，保守先 ≤100Hz |
| `uart_0_baud_rate` | Type-C 通讯波特率，默认 921600 |
| `uart_1_baud_rate` | PPS/Lidar 口波特率，默认 9600 |
| `uart_2_baud_rate` | GPS 口波特率，默认 115200 |
| `use_gps` / `use_pps` | GPS 读取开关 / PPS 同步开关 |
| `xtal_diff` | 晶振偏差修正（2027 已删除） |
| `version` | V4 = 400，V3/MINI = 300 |
| `imu` | 缺省 true；false 时不发自带 IMU 数据（可选键） |
| `mid360` | 缺省 true；false 切其他雷达同步格式（可选键） |
| `sleep` | 上电后延迟启动秒数，默认 5（可选键） |
| `cam1_ms..cam4_ms`, `imu2_ms`, `pps_ms` | 触发高电平脉宽（ms），2027 改为占空比（可选键） |

V4-2026 的 `xtal_diff` 需要人工填；2027 由 GPS/RTK PPS 自动驯服。2026 报文格式与 2027 除配置与触发参数外，`cfg/log/GNSS/t/imu` 字段含义基本相同。

## 6. 常见现象

- 发完配置没有反馈/读取为空：串口被占用、端口号因重启改变、或波特率不一致；确认 921600，重插线后重试。
- 2027 发旧键后行为没变：旧键被忽略并走默认值，改用 2027 键名并重新下发。
- LED 频率和设置不一致：先确认发的是该代固件支持的键，再回读配置；小数频率会被拒。
- LED 不闪：确认固件刷写成功（有 LED 全亮→5s→闪的过程），供电是否够，是否进了 BOOT 模式未退出。
- 网口 ping 不通：用 USB 回读 IP/掩码，确认主机同网段且没有其他 DHCP 冲突；插拔网线后重新上电。
