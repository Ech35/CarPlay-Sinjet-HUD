# 版本与下载选择

下载前在设备上核对项目号或 HUD 模块号。

[路先行盒子 IMG](#路先行盒子-img) · [信界 HUD PAK](#信界-hud-pak) · [HUD 刷写工具](#hud-刷写工具)

## 路先行盒子 IMG

打开盒子管理页，在设备名称下方查看完整版本。中间一段是项目号。例如下图中的 **8952** 对应 U6A，完整底包版本是 **26052617.8952.1**。

![盒子管理页版本局部，框出 26052617.8952.1 中的 8952](../assets/docs/box-project-number.webp)

| 盒子与底包 | 刷写文件 | 版本与构建 |
| :--- | :--- | :--- |
| **路先行 U6A** · `26052617.8952.1` | [R2c IMG](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.1.1/8952_26052617.8952.1_HUD_R2c.img) | [版本说明](../releases/u6a-8952-r2c.md) · [从底包构建](build.md#u6a-r2c) |
| **路先行 U5** · `26051317.2734.2` | **[R24a IMG](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.2.0/U5_2734_R24a.img)** | [版本说明](../releases/u5-2734-r24a.md) · [配套设置](u5-r24a-sa0-r7.md) |

路先行原厂盒子固件、Android 刷写工具和操作步骤见[盒子刷写教程](luxianxing-flashing.md)。使用其他品牌或项目号，先看[跨品牌适配](box-porting.md)。

U6A R2c 修复了开机读取配置过早的问题。它会等待 CarPlay 就绪后恢复设备和开关，配置晚到则继续重试，并尊重用户手动关闭。

R2c 的 HUD 自动连接已据实机反馈验证通过。离线检查覆盖后台启动、ARM 接口、蓝牙和导航转发。R2b 已停用。

## 信界 HUD PAK

打开车载助手的「关于 → 模块」，核对弹窗中 **Module** 下方的完整型号。图中的 **HUDBAFB0** 对应 FB0。SA0 设备应显示 **HUDBASA0**。

![车载助手模块弹窗局部，框出 HUDBAFB0](../assets/docs/hud-module-number.webp)

| HUD 模块号 | 刷写文件 | 版本与构建 |
| :--- | :--- | :--- |
| `HUDBAFB0` | [201013 R1 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.1.1/mcu_HUDBAFB0_201013.pak) | [版本说明](../releases/hud-bafb0-201013-r1.md) · [从底包构建](build.md#fb0-专用固件) |
| `HUDBASA0` | **[231002 R7 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.2.0/mcu_HUDBASA0_231002_R7.pak)** | [版本说明](../releases/hud-basa0-231002-r7.md) · [配套设置](u5-r24a-sa0-r7.md) |

上表是改装成品。用于资源适配的原厂底包见[信界 HUD 原厂固件存档](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/sinjet-hud-stock-20261127)。

FB0 补图基于同型号 201012，内部版本为 20201013，增加 40–85 共 46 个槽位。四个仪表主题共用一套 68×68 导航图。该版本已据实机反馈刷写成功。

SA0 231002 R7 内部版本20231002，保留三主题补图与BM留白修正，并提供底部通用文字V2和时钟显示等既有扩展。配套U5 R23及后续，当前选R24a；不适用于FB0。确认配套后按[功能表](u5-r24a-sa0-r7.md#r7-配套后能开启哪些功能)开启选项。当前版本高于20231002时不要直接降级。

成品的字节数、MD5 和 SHA-256 见[清单](../releases/manifest.json)。在 Windows PowerShell 运行 `Get-FileHash -LiteralPath '你的固件文件.img' -Algorithm SHA256` 可核对下载文件。自行构建的 U6A 镜像可能因工具链产生不同哈希，按[构建与验证说明](build.md#u6a-r2c)核对。

## HUD 刷写工具

| 平台 | 下载 | 说明 |
| :--- | :--- | :--- |
| **Android 6.0+** | **[信界 HUD 刷写器 0.3.0 APK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SinjetHUD-Flasher-0.3.0.apk)** | [六步教程](hud-flasher.md) · [源码](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SinjetHUD-Flasher-0.3.0-source.zip) · [SHA-256](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SHA256SUMS.txt) |
| iOS | [bylinxx / SinjetHUDTool](https://github.com/bylinxx/SinjetHUDTool) · [1.0 Release](https://github.com/bylinxx/SinjetHUDTool/releases/tag/1.0) | 独立车友工具；部分构建似乎会因块验证阻止补图包导入，见[核对范围](hud-flasher.md#ios-车友工具与块校验不通过) |

HUD 刷写器导入 PAK；盒子刷写工具导入 IMG，两者不能混用。Android 工具的版本号不等于 HUD 固件版本，不需要因此更换设备对应的固件。

## U5 / SA0 历史版

以下仅作历史下载与旧源码对照，新的配套使用优先看上表。

| 历史版 | 下载 | 说明 |
| :--- | :--- | :--- |
| U5 R18 | [IMG](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.1.1/2734_26051317.2734.2_HUD_R18.img) | [原说明](../releases/u5-2734-r18.md)，不含R24a的全部扩展和新界面 |
| SA0 230928 R3 | [PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.1.1/mcu_HUDBASA0.pak) | [原说明](../releases/hud-basa0-230928-r3.md)，没有R7底部V2通道 |

R24a IMG：6,570,029字节，SHA-256 `5a50779764cd12f64627442fd8dc61ed0e71103fca1474dc4b7e03d4939fe7fc`。

R7 PAK：4,124,672字节，SHA-256 `bb519e85707aa52cdfd3eb5846359b348f06031f406d1e08bcbb037be62649e9`。
