<p align="center">
  <img src="assets/picture/main_logo.png" alt="SimpleSensorSync" style="width:50%;">
</p>

<p align="center">
  <em>安定 · 簡単 · 高精度</em>
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README_CN.md">中文</a> | <a href="README_JA.md">日本語</a> | <a href="README_KO.md">한국어</a>
</p>

---

# 🚀 [シンプルで使いやすいマルチセンサ同期ソリューション](https://github.com/InfiniteSenseLab/SimpleSensorSync/wiki)

マルチセンサの時間同期は、特にセンサフュージョンシステムにおいて非常に重要な課題です。不正な時間同期はデータ融合の誤りを引き起こし、システム性能に悪影響を与えます。多くの研究者にとって、これは低レベルで複雑な問題であり、研究の中心ではありません。時間同期に苦心するよりも、センサフュージョンアルゴリズムの設計に多くの精力を注ぐべきです。そこで私たちは、時間同期を悩みの種にしないために、このシステムを設計しました。

<p align="center">
  <img alt="SimpleSensorSync V4 ボード" src="assets/picture/v4_board.png" width="45%">
  &nbsp;&nbsp;&nbsp;
  <img alt="SimpleSensorSync センサ接続" src="assets/picture/link/all_sensor.png" width="45%">
</p>

## 特徴

- ✨ **最小限の依存関係** — コンパイルオーバーヘッドを削減し、ビルドを高速化。
- 🤖 **ROS2 & Python 対応** — 最新のロボティクスやスクリプトワークフローに簡単に統合。
- ⏱ **より高精度な同期機構** — より正確な時間調整を提供。
- 📡 **透明な JSON データプロトコル** — より明確で柔軟な通信。
- ⚙️ **シンプルな設定** — 簡単に始められ、カスタマイズも容易。
- 📜 **ログ機能の強化** — より網羅的な記録で、デバッグを効率化。
- 🌐 **柔軟なマルチプラットフォーム展開** — ZeroMQ により、組み込み・デスクトップ・クラウド環境に対応。
- 🔗 **混合信号の協調管理** — 複数カメラ、LiDAR、IMU、GPS をまとめて同期可能。
- 🔄 **複数の同期ボードに対応** — V3 / V4 / MINI。
- 🛡️ **安全で信頼性が高い** — より安全な電源と配線設計。

## ニュース

- **2027 プレビュー版ファームウェアを公開** — [ダウンロード](https://github.com/InfiniteSenseLab/SimpleSensorSync/blob/main/firmware/FIRMWARE_2027_Preview.uf2) · [設定ツール](https://infinitesenselab.github.io/products/simplesensorsync/studio.html?fw=2027)（500 Hz 同期対応、固定時刻同期対応、GPS データ解析による時刻同期、より正確なデューティ比、リンク遅延解析）
- [プロジェクトドキュメントと使用ガイド](https://infinitesenselab.github.io/products/simplesensorsync/index.html)
- 2026 年 9 月 16 日以降に出荷されたバージョンでは、オンボード IMU が ICM42670P に変更されました。
- パルスデューティ比の調整に対応。
- オンボード IMU の周波数（姿勢解算）を 200 Hz に向上。
- Python SDK をリリース。

<p align="center">
  <img src="https://github.com/user-attachments/assets/6787bf44-0433-4cee-9843-9e48ebab3e41" alt="SimpleSensorSync セットアップ例" width="400">
  &nbsp;&nbsp;&nbsp;
  <img src="assets/picture/web.png" alt="SimpleSensorSync ウェブツール" width="400">
</p>

## 対応デバイス

| デバイス種類 | ブランド | 同期方式 |
| --- | --- | --- |
| 産業用カメラ（Ethernet） | Hikvision / HikRoboSense / Daheng / Jinghang / PointGrey / Basler / ... | PWM |
| 産業用カメラ（USB） | Hikvision / HikRoboSense / Daheng / Jinghang / PointGrey / Basler / ... | PWM |
| 特殊カメラ | OAK / ... | PWM |
| サードパーティ IMU | Xsens シリーズ / HiPNUC / ... | PWM |
| 3D LiDAR | Mid360 / Mid70 / RoboSense / Tele-15 / Horizon シリーズ / Ouster / ... | PPS |
| RTK / GPS / GNSS | NMEA 0183 対応のすべてのデバイス | NMEA |
| ホスト（ARM / x86） | Intel / AMD / Jetson / RockChip / ... | PTP |

## AI Agent Skill

このリポジトリにはすぐに使える AI エージェント用スキル（[SKILL.md](.agents/skills/simplesensorsync-use/SKILL.md)）が含まれており、配線、ファームウェア、ボード設定、C++/Python SDK、ROS、トラブルシューティングをカバーしています。

このリポジトリを AI コーディングエージェント（Claude Code、Codex、DeepSeek Harness など）で開き、以下を送信してください：

```text
simplesensorsync-use スキルを使って、私の V4 ボードの 4 チャンネルのカメラトリガー周波数を 20Hz に設定し、NetCam サンプルをビルドして実行してください。
```

## お問い合わせ

[【タオバオ】マルチカメラ同期 IMU LiDAR Mid360 ハードウェア同期ボード GPS Ethernet Serial 産業用カメラ ROS](https://item.taobao.com/item.htm?abbucket=20&id=832624497202&mi_id=0000hMPUBSVCRAYonU3gjxDgfdY-8yA6by6IijyfYwEQCjc&ns=1&priceTId=214787c217683999683236296e0ff7&skuId=5934998856763&spm=a21n57.1.hoverItem.1&utparam=%7B%22aplus_abtest%22%3A%229758fee20f89c46fbabfb29784cc8409%22%7D&xxc=taobaoSearch) — リンクをクリックして直接開くか、タオバオでタイトルを検索してください。

## 謝辞

同期ボードは今や多くのユーザーにご利用いただいています 🎉

ご意見や Issue の作成を歓迎します 🛠️📝

一緒に改善していきましょう！お役に立てたなら、ぜひ ⭐ を付けてください。
