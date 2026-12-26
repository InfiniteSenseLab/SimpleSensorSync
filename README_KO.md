<p align="center">
<img  style="width:50%;"  alt="Logo" src="assets/picture/main_logo.png">
<br>
<em>안정 · 사용 간편 · 정밀</em>
<br>
</p>
<p align="center">
<a href="README.md">English</a> | <a href="README_CN.md">中文</a> | <a href="README_JA.md">日本語</a>
</p>

---

# 🚀 [간단하고 사용하기 쉬운 다중 센서 동기화 솔루션](https://github.com/InfiniteSenseLab/SimpleSensorSync/wiki)!
   다중 센서의 시간 동기화는 매우 중요한 문제이며, 특히 센서 융합 시스템에서 그렇습니다. 잘못된 시간 동기화는 데이터 융합 오류를 초래하고 시스템 성능에 영향을 줍니다. 대부분의 연구자에게 이것은 저수준의 복잡한 문제이며 연구의 중심이 아닙니다. 시간 동기화에 고민하기보다는 센서 융합 알고리즘 설계에 더 많은 노력을 기울여야 합니다. 그래서 우리는 시간 동기화를 더 이상 어려운 문제가 아닌 것으로 만들기 위해 이 시스템을 설계했습니다.

<p align="center">
  <img alt="Image 1" src="assets/picture/v4_board.png" width="45%">
  &nbsp;&nbsp;&nbsp;
  <img alt="Image 2" src="assets/picture/link/all_sensor.png" width="45%">
</p>

---

✨ 최소한의 의존성 – 컴파일 오버헤드를 줄여 더 빠른 빌드.
🤖 ROS2 & Python 지원 – 최신 로보틱스 및 스크립트 워크플로에 쉽게 통합.
⏱ 더 정확한 동기화 메커니즘 – 더 높은 정밀도의 시간 조정 제공.
📡 투명한 데이터 프로토콜 (JSON) – 더 명확하고 유연한 통신.
⚙️ 간편한 설정 – 쉽게 시작하고 더 편리하게 사용자화.
📜 로깅 강화 – 더 포괄적인 기록으로 더 효율적인 디버깅.
🌐 유연한 멀티 플랫폼 배포 – (ZeroMQ) 임베디드/데스크톱/클라우드 환경 지원.
🔗 다중 카메라 📷, LiDAR ⦿, IMU 🧭, GPS 🛰 혼합 신호 협조 관리 지원.
🔄 다중 동기화 보드 지원 - V3/V4/MINI.
🛡️ 안전하고 신뢰할 수 있음 – 더 안전한 전원 및 배선 설계 🚫.

# 뉴스

>1. 2027 프리뷰 펌웨어 출시 — [다운로드](https://github.com/InfiniteSenseLab/SimpleSensorSync/blob/main/firmware/FIRMWARE_2027_Preview.uf2), 대응 [설정 도구](https://infinitesenselab.github.io/products/simplesensorsync/studio.html?fw=2027) (1. 500Hz 동기화 지원, 2. 고정 시간 시각 동기화 지원, 3. GPS 데이터 파싱 시간 동기화, 4. 더 정확한 듀티 사이클, 5. 링크 지연 분석).
>2. [프로젝트 문서 및 사용 안내](https://infinitesenselab.github.io/products/simplesensorsync/index.html)
>3. 2026년 9월 16일 이후 버전부터 온보드 IMU가 ICM42670P로 변경되었습니다.
>4. 새로운 Python 버전 사용 문서.
>5. 트리거 핀 전류를 12mA로 증가시켜 핀 구동 능력 향상.
>6. 펄스 듀티 사이클 조정 지원.
>7. 온보드 IMU 주파수 (자세 해석) 200HZ로 향상.
>8. Python-SDK 출시, 동기화 시각화 도구 출시.

<table>
<tr>
<td align="center">
<img src="https://github.com/user-attachments/assets/6787bf44-0433-4cee-9843-9e48ebab3e41" width="400">
</td>

<td align="center">
<img src="assets/picture/web.png" width="400">
</td>
</tr>
</table>

# 지원 장치

| 장치 유형 | 브랜드 | 동기화 방식 |
|------------------|-----------------------------------|-------------|
| 산업용 카메라 (Ethernet) | Hikvision/HikRoboSense/Daheng/Jinghang/PointGrey/Basler/... | PWM         |
| 산업용 카메라 (USB)      | Hikvision/HikRoboSense/Daheng/Jinghang/PointGrey/Basler/... | PWM         |
| 특수 카메라   | OAK/...                           | PWM         |
| 서드파티 IMU   | Xsens Series/HiPNUC...            | PWM         |
| 3D LiDAR          | Mid360/Mid70/RoboSense/Tele-15/Horizon Series/Ouster/... | PPS        |
| RTK/GPS/GNSS      | NMEA0183을 지원하는 모든 장치      | NMEA        |
| 호스트 (ARM/X86)    | Intel/AMD/Jetson/RockChip/...     | PTP         |

# AI Agent Skill

이 저장소에는 바로 사용할 수 있는 AI 에이전트 스킬([SKILL.md](.agents/skills/simplesensorsync-use/SKILL.md))이 포함되어 있으며, 배선, 펌웨어, 보드 설정, C++/Python SDK, ROS, 문제 해결을 다룹니다.

이 저장소를 AI 코딩 에이전트(Claude Code, Codex, DeepSeek Harness 등)에서 열고 아래와 같이 보내세요:

```text
simplesensorsync-use 스킬을 사용해 내 V4 보드의 4개 카메라 트리거 주파수를 20Hz로 설정하고, NetCam 예제를 빌드해서 실행해 주세요.
```

# 문의

[【타오바오】다중 카메라 동기화 IMU LiDAR Mid360 하드웨어 동기화 보드 GPS Ethernet Serial 산업용 카메라 ROS
링크를 클릭해 바로 열거나 타오바오에서 검색](https://item.taobao.com/item.htm?abbucket=20&id=832624497202&mi_id=0000hMPUBSVCRAYonU3gjxDgfdY-8yA6by6IijyfYwEQCjc&ns=1&priceTId=214787c217683999683236296e0ff7&skuId=5934998856763&spm=a21n57.1.hoverItem.1&utparam=%7B%22aplus_abtest%22%3A%229758fee20f89c46fbabfb29784cc8409%22%7D&xxc=taobaoSearch)

# 감사

동기화 보드는 점점 더 많은 사용자에게 사용되고 있습니다 🎉
의견 제안과 Issue 생성을 환영합니다 🛠️📝
함께 더 나은 제품을 만들어 갑시다! 도움이 되셨다면 ⭐ 를 잊지 마세요.
