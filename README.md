<p align="center">
  <img src="assets/picture/main_logo.png" alt="SimpleSensorSync" style="width:50%;">
</p>

<p align="center">
  <em>Stable · Easy to Use · Precise</em>
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README_CN.md">中文</a> | <a href="README_JA.md">日本語</a> | <a href="README_KO.md">한국어</a>
</p>

---

# 🚀 [A Simple and Easy-to-Use Multi-Sensor Synchronization Solution](https://github.com/InfiniteSenseLab/SimpleSensorSync/wiki)

Time synchronization is a critical issue for multi-sensor systems, especially for sensor fusion. Incorrect time alignment causes data fusion errors and degrades system performance. For most researchers, however, it is a low-level, complex problem outside their research focus. More effort should go into designing sensor fusion algorithms than into struggling with time synchronization. That is why we designed this system — to make time synchronization no longer a hassle.

<p align="center">
  <img alt="SimpleSensorSync V4 board" src="assets/picture/v4_board.png" width="45%">
  &nbsp;&nbsp;&nbsp;
  <img alt="SimpleSensorSync sensor connections" src="assets/picture/link/all_sensor.png" width="45%">
</p>

## Features

- ✨ **Minimal dependencies** — lower compilation overhead for faster builds.
- 🤖 **ROS2 & Python support** — easy integration into modern robotics and scripting workflows.
- ⏱ **More accurate synchronization** — higher-precision time coordination.
- 📡 **Transparent JSON protocol** — clearer and more flexible communication.
- ⚙️ **Simpler configuration** — easy to get started, convenient to customize.
- 📜 **Enhanced logging** — more comprehensive records for more efficient debugging.
- 🌐 **Flexible multi-platform deployment** — embedded, desktop and cloud deployments via ZeroMQ.
- 🔗 **Mixed-signal support** — coordinate multiple cameras, LiDARs, IMUs and GPS together.
- 🔄 **Multiple sync boards** — V3 / V4 / MINI.
- 🛡️ **Safe and reliable** — safer power and wiring design.

## News

- **2027 preview firmware released** — [download](https://github.com/InfiniteSenseLab/SimpleSensorSync/blob/main/firmware/FIRMWARE_2027_Preview.uf2) · [configuration tool](https://infinitesenselab.github.io/products/simplesensorsync/studio.html?fw=2027) (500 Hz synchronization support, fixed-time time alignment support, GPS data parsing for time alignment, more accurate duty cycle, link delay analysis)
- [Project Documentation & User Guide](https://infinitesenselab.github.io/products/simplesensorsync/index.html)
- Boards shipped after September 16, 2026 use the ICM42670P onboard IMU.
- Pulse duty cycle adjustment supported.
- Onboard IMU frequency (attitude solution) increased to 200 Hz.
- Python SDK released.

<p align="center">
  <img src="https://github.com/user-attachments/assets/6787bf44-0433-4cee-9843-9e48ebab3e41" alt="SimpleSensorSync setup" width="400">
  &nbsp;&nbsp;&nbsp;
  <img src="assets/picture/web.png" alt="SimpleSensorSync web tool" width="400">
</p>

## Supported Devices

| Device Type | Brand(s) | Sync Method |
| --- | --- | --- |
| Industrial camera (Ethernet) | Hikvision / HikRoboSense / Daheng / Jinghang / PointGrey / Basler / ... | PWM |
| Industrial camera (USB) | Hikvision / HikRoboSense / Daheng / Jinghang / PointGrey / Basler / ... | PWM |
| Special camera | OAK / ... | PWM |
| Third-party IMU | Xsens series / HiPNUC / ... | PWM |
| 3D LiDAR | Mid360 / Mid70 / RoboSense / Tele-15 / Horizon series / Ouster / ... | PPS |
| RTK / GPS / GNSS | All devices supporting NMEA 0183 | NMEA |
| Host (ARM / x86) | Intel / AMD / Jetson / RockChip / ... | PTP |

## AI Agent Skill

This repository includes a ready-to-use agent skill ([SKILL.md](.agents/skills/simplesensorsync-use/SKILL.md)) covering wiring, firmware, board configuration, the C++/Python SDK, ROS and troubleshooting.

Open the repository in your AI coding agent (Claude Code, Codex, DeepSeek Harness, etc.) and send:

```text
Use the simplesensorsync-use skill to set the 4 camera trigger frequencies on my V4 board to 20Hz, then build and run the NetCam example.
```

## Contact

[【Taobao】Multi-camera sync IMU LiDAR Mid360 hardware sync board GPS Ethernet Serial industrial camera ROS](https://item.taobao.com/item.htm?abbucket=20&id=832624497202&mi_id=0000hMPUBSVCRAYonU3gjxDgfdY-8yA6by6IijyfYwEQCjc&ns=1&priceTId=214787c217683999683236296e0ff7&skuId=5934998856763&spm=a21n57.1.hoverItem.1&utparam=%7B%22aplus_abtest%22%3A%229758fee20f89c46fbabfb29784cc8409%22%7D&xxc=taobaoSearch) — click the link to open directly, or search the title on Taobao.

## Thanks

The sync board is now used by more and more users 🎉

Suggestions and issues are always welcome 🛠️📝

Let's make it better together — and if you find it useful, don't forget to leave a ⭐.
