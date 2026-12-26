<p align="center">
  <img src="assets/picture/main_logo.png" alt="SimpleSensorSync" style="width:50%;">
</p>

<p align="center">
  <em>稳定 · 易用 · 精准</em>
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README_CN.md">中文</a> | <a href="README_JA.md">日本語</a> | <a href="README_KO.md">한국어</a>
</p>

---

# 🚀 [一个简单易用的多传感器同步方案](https://github.com/InfiniteSenseLab/SimpleSensorSync/wiki)

多传感器的时间同步至关重要，尤其对多传感器融合系统而言。错误的时间对齐会导致数据融合出错并影响系统性能。对大多数研究者来说，这是一个底层且复杂的问题，并非他们的研究方向。精力更应投入到传感器融合算法的设计上，而不是耗费在时间同步上。因此，我们设计了这套系统，让时间同步不再是一件难事。

<p align="center">
  <img alt="SimpleSensorSync V4 同步板" src="assets/picture/v4_board.png" width="45%">
  &nbsp;&nbsp;&nbsp;
  <img alt="SimpleSensorSync 传感器连接" src="assets/picture/link/all_sensor.png" width="45%">
</p>

## 特性

- ✨ **精简依赖** — 降低编译开销，构建更快。
- 🤖 **支持 ROS2 & Python** — 轻松集成现代机器人与脚本化工作流。
- ⏱ **更精准的同步机制** — 提供更高精度的时间协调。
- 📡 **透明的 JSON 数据协议** — 通信更清晰、更灵活。
- ⚙️ **更简单的配置** — 轻松上手，定制更便捷。
- 📜 **增强的日志功能** — 记录更全面，调试更高效。
- 🌐 **多平台灵活部署** — 基于 ZeroMQ，支持嵌入式、桌面与云端部署。
- 🔗 **混合信号协同** — 支持多路相机、激光雷达、IMU 与 GPS 协同管理。
- 🔄 **支持多款同步板** — V3 / V4 / MINI。
- 🛡️ **安全可靠** — 更安全的电源与接线设计。

## 新闻

- **2027 预览版固件已发布** — [下载](https://github.com/InfiniteSenseLab/SimpleSensorSync/blob/main/firmware/FIRMWARE_2027_Preview.uf2) · [配置工具](https://infinitesenselab.github.io/products/simplesensorsync/studio.html?fw=2027)（支持 500 Hz 同步、固定时间对时、GPS 数据解析对时、更精确的占空比、链路延迟分析）
- [项目文档与使用说明](https://infinitesenselab.github.io/products/simplesensorsync/index.html)
- 2026 年 9 月 16 日之后出货的版本，板载 IMU 更换为 ICM42670P。
- 支持脉冲占空比调节。
- 板载 IMU 频率（航姿解算）提升至 200 Hz。
- 发布 Python SDK。

<p align="center">
  <img src="https://github.com/user-attachments/assets/6787bf44-0433-4cee-9843-9e48ebab3e41" alt="SimpleSensorSync 配置示例" width="400">
  &nbsp;&nbsp;&nbsp;
  <img src="assets/picture/web.png" alt="SimpleSensorSync 网页工具" width="400">
</p>

## 支持设备

| 设备类型 | 品牌 | 同步方式 |
| --- | --- | --- |
| 工业相机（网口） | 海康 / 华睿 / 大恒 / 京航 / PointGrey / Basler / ... | PWM |
| 工业相机（USB） | 海康 / 华睿 / 大恒 / 京航 / PointGrey / Basler / ... | PWM |
| 特殊相机 | OAK / ... | PWM |
| 第三方 IMU | Xsens 系列 / HiPNUC / ... | PWM |
| 3D 激光雷达 | Mid360 / Mid70 / RoboSense / Tele-15 / Horizon 系列 / Ouster / ... | PPS |
| RTK / GPS / 组合导航 | 所有支持 NMEA 0183 的设备 | NMEA |
| 主机（ARM / x86） | Intel / AMD / Jetson / RockChip / ... | PTP |

## AI Agent Skill

本仓库自带一个可直接使用的 AI Agent skill（[SKILL.md](.agents/skills/simplesensorsync-use/SKILL.md)），覆盖接线、固件、板卡配置、C++/Python SDK、ROS 与故障排查。

在 AI 编程助手（Claude Code、Codex、DeepSeek Harness 等）中打开本仓库，发送：

```text
请使用 simplesensorsync-use skill 把我的 V4 同步板的 4 路相机触发频率设为 20Hz，然后编译并运行 NetCam 示例。
```

## 联系方式

[【淘宝】多相机同步 IMU 激光雷达 Mid360 硬件同步板 GPS 网口串口工业相机 ROS](https://item.taobao.com/item.htm?abbucket=20&id=832624497202&mi_id=0000hMPUBSVCRAYonU3gjxDgfdY-8yA6by6IijyfYwEQCjc&ns=1&priceTId=214787c217683999683236296e0ff7&skuId=5934998856763&spm=a21n57.1.hoverItem.1&utparam=%7B%22aplus_abtest%22%3A%229758fee20f89c46fbabfb29784cc8409%22%7D&xxc=taobaoSearch) — 点击链接直接打开，或在淘宝搜索标题。

## 致谢

同步板已经被越来越多的小伙伴使用 🎉

欢迎大家多提建议、创建 Issue 🛠️📝

一起把它做得更好！如果觉得不错，别忘了点个 ⭐。
