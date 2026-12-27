# CA0 261127 R1 显示扩展候选

> **[悦联联动恢复候选 · SA0 R12a / CA0 R1a](hud-legacy-link.md)**　中后期改款车型请自行测试。 [下载与校验](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/hud-legacy-link-rc1)

**仅 HUDBACA0，离线通过、尚待实机。** [主PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/mcu_HUDBACA0_261127_R1.pak) · [源码ZIP](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/CA0_261127_R1_Source.zip) · [仓库源码](../src/hud-baca0-r1/README.md) · [校验清单](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/SHA256SUMS.txt)

## 哪些是原生，哪些是新增

| 功能 | 本次处理 |
| :--- | :--- |
| 完整动作图标 | 原bylinxx 261126资源和映射保留，未改PNG |
| 时钟 | 启用已有功能标志，沿用原RTC、HH:MM和有效时间判断；无校时时不凭空显示准确时间 |
| 整体路线 | 复用原CA0圆头、灰蓝、位移节点和距离链，不另画矩形；路线右移8px，小车锚点下移1px |
| 消息短提示 | 原标题/正文与约3.8秒消隐链保持；原261126已经有这个基础 |
| 底部三栏 | 新增V2分槽UTF-8，每槽31字节；左时间、中到达、右里程；调试与胎压告警时让位 |
| 布局 | 三主题巡航20px/32px框；MI巡航、挡位和Auto Hold避让，三栏位置固定 |

不改变原厂CAN、启停、D挡判定、车型检查、折叠和启动RAM。本轮不含SA0启停/D挡数字菜单移植。原生时钟收到有效时间后也可出现在菜单等原厂页面；底部三栏仅蓝牙导航页。

## 配套发送端

| 盒子 | 本轮可对应的通道 |
| :--- | :--- |
| U6A 8952 R3 | 转向、距离、顶部、车道、底部三栏、整体路线；未集成自动校时和7/8车道消息生产端 |
| U5 2734 R24a | 上述显示，以及按需启用的自动校时、7/8车道短提示 |

盒子相应扩展开关默认关闭，先核对HUD版本，再分别开启回测。没有消息或校时发送端时，仅有HUD组件不会自动产生内容。原生剩余距离为0时不补发100%，结束/清除负责移除路线。

## 刷写与恢复

停车稳定供电，退出占用HUD的其他应用。按[手机刷写教程](hud-flasher.md)完成“传输→文件就绪→确认安装→重连核对261127”，退出刷写器再让盒子连接。先测原导航、菜单和点火/熄火，再逐项开启三栏、路线、校时与消息；保留同次日志和照片反馈。

需要恢复原261126补图功能时，使用[261128备用恢复包](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/mcu_HUDBACA0_261128_restore_261126.pak)。**它不是主包之后必刷的一步**，也不是原厂或Bootloader救砖包。其日期更高，恢复后再次升级须使用更高版本。

主包4,587,520字节，SHA-256：`f43a13e9a01c8916542e36a2ab5bf03f76a3940efc5571311077b8f71f9d2ea3`。固定原作者与基线来源见[261126备份](ca0-261126-backup.md)；[验证报告](../reports/ca0-r1-public.json)与[完整候选Release](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.5.0-rc1)分别列明离线边界。
