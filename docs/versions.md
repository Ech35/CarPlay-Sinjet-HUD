> **[悦联联动恢复候选 · SA0 R12a / CA0 R1a](hud-legacy-link.md)**　中后期改款车型请自行测试。 [下载与校验](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/hud-legacy-link-rc1)

> **FB0 最新显示修复候选为 [201018 R3](fb0-r3.md)，尚待实机回测。** 旧 R2a 后续发现路线、小车、布局与车速首帧问题；旧 201014 R2 继续停用。CA0 新增 [261127 R1 显示扩展候选](ca0-r1.md)，同样待实机。

# 版本与下载选择

下载前在设备上核对项目号或 HUD 模块号。最新的 FB0 修复版及回退包见 **[v0.4.1](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.4.1)**；U6A R3、U5、SA0 和刷写器合集仍见 [v0.4.0](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.4.0)，旧 Release 保留。

[路先行盒子 IMG](#路先行盒子-img) · [信界 HUD PAK](#信界-hud-pak) · [HUD 刷写工具](#hud-刷写工具)

## 路先行盒子 IMG

打开盒子管理页，在设备名称下方查看完整版本。中间一段是项目号。例如下图中的 **8952** 对应 U6A，完整底包版本是 **26052617.8952.1**。

![盒子管理页版本局部，框出 26052617.8952.1 中的 8952](../assets/docs/box-project-number.webp)

| 盒子与底包 | 刷写文件 | 版本与构建 |
| :--- | :--- | :--- |
| **路先行 U6A** · `26052617.8952.1` | **[R3 IMG](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/8952_26052617.8952.1_HUD_R3.img)** | [新增功能与设置](fb0-r2-u6a-r3.md) · [版本说明](../releases/u6a-8952-r3.md) · [源码](../src/u6a-8952-r3/README.md) |
| **路先行 U5** · `26051317.2734.2` | **[R24a IMG](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/U5_2734_R24a.img)** | [版本说明](../releases/u5-2734-r24a.md) · [配套设置](u5-r24a-sa0-r7.md) |

路先行原厂盒子固件、Android 刷写工具和操作步骤见[盒子刷写教程](luxianxing-flashing.md)。使用其他品牌或项目号，先看[跨品牌适配](box-porting.md)。

U6A R3新增顶部选择、底部三栏与路线进度，并保留R2c开机配置恢复。新增显示已离线验证、待实机；[原R2c](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.3.0/8952_26052617.8952.1_HUD_R2c.img)继续保留。

U6A R2c 修复了开机读取配置过早的问题。它会等待 CarPlay 就绪后恢复设备和开关，配置晚到则继续重试，并尊重用户手动关闭。

R2c 的 HUD 自动连接已据实机反馈验证通过。离线检查覆盖后台启动、ARM 接口、蓝牙和导航转发。R2b 已停用。

## 信界 HUD PAK

打开车载助手的「关于 → 模块」，核对弹窗中 **Module** 下方的完整型号。图中的 **HUDBAFB0** 对应 FB0。SA0 设备应显示 **HUDBASA0**。

![车载助手模块弹窗局部，框出 HUDBAFB0](../assets/docs/hud-module-number.webp)

| HUD 模块号 | 刷写文件 | 版本与构建 |
| :--- | :--- | :--- |
| `HUDBAFB0` | **[201018 R3 候选 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/mcu_HUDBAFB0_201018_R3.pak)** | [显示修复、回测和恢复](fb0-r3.md) · [源码](../src/hud-bafb0-r3/README.md)；待实机 |
| `HUDBASA0` | **[231018 R12a 联动候选](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-legacy-link-rc1/mcu_HUDBASA0_231018_R12a.pak)** | [改动和注意事项](hud-legacy-link.md) · [源码](../src/hud-legacy-link/README.md) |
| `HUDBASA0` | **[231010 R12 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/mcu_HUDBASA0_231010_R12.pak)** | [版本变化](../releases/hud-basa0-231010-r12.md) · [设置与使用](sa0-r12.md) · [构建源码](../src/hud-sa0-r12/README.md) |
| `HUDBACA0` | **[261129 R1a 联动候选](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-legacy-link-rc1/mcu_HUDBACA0_261129_R1a.pak)** | [改动和注意事项](hud-legacy-link.md) · [源码](../src/hud-legacy-link/README.md) |
| `HUDBACA0` | **[261127 R1 候选 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/mcu_HUDBACA0_261127_R1.pak)** | [原生基础与扩展](ca0-r1.md) · [源码](../src/hud-baca0-r1/README.md)；[原261126备份](ca0-261126-backup.md)保留 |

上表是改装成品。用于资源适配的原厂底包见[信界 HUD 原厂固件存档](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/sinjet-hud-stock-20261127)。

以下 R2a 为历史记录，后续显示问题及 R3 候选见[修复说明](fb0-r3.md)。FB0 R2a内部版本为20201016，修复旧R2新增小车控件的图片结构越界，并将新增控件初始设为隐藏；配套U6A仍为R3。离线检查通过，2026-12-16 已收到用户实机测试正常的反馈。旧 201014 R2 继续停用。历史[201013 R1](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.3.0/mcu_HUDBAFB0_201013.pak)补图基于同型号201012，增加 40–85 共 46 个槽位。四个仪表主题共用一套 68×68 导航图。该版本已据实机反馈刷写成功。

SA0最新R12内部20231010，继承R7显示通道及R11启停功能，标准/BM巡航数字改为20像素。新字号离线通过、待实屏；R11启停已有正常使用反馈。配套U5仍选R24a，见[使用与启停菜单](sa0-r12.md)。只需要既有显示且已刷R7时可以保留，不必降级或重复刷写。

**CA0 261126 原始补图文件现由本仓库独立备份。** 原作者 bylinxx，来源 SinjetHUDTool 1.0；内部版本 20261126，4,587,520 字节，保持原文件。625 条头部/MD5 和 1120 个顶层块校验槽通过，本次未实机刷写。仅为动作补图，不包含本项目后续显示通道移植；详见[来源与范围](ca0-261126-backup.md)。第三方 IPA 不随本次备份发布。

成品的字节数、MD5 和 SHA-256 见[清单](../releases/manifest.json)。在 Windows PowerShell 运行 `Get-FileHash -LiteralPath '你的固件文件.img' -Algorithm SHA256` 可核对下载文件。自行构建的 U6A 镜像可能因工具链产生不同哈希，按[构建与验证说明](build.md#u6a-r2c)核对。

U6A R3 与 SA0 R7 及保留相应通道的后续版本在协议层可搭配；三栏、路线和未集成功能见[兼容对照](u6a-sa0-compatibility.md)，组合实机仍待核验。

## HUD 刷写工具

| 平台 | 下载 | 说明 |
| :--- | :--- | :--- |
| **Android 6.0+** | **[信界 HUD 刷写器 0.3.0 APK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/SinjetHUD-Flasher-0.3.0.apk)** | [六步教程](hud-flasher.md) · [源码](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/SinjetHUD-Flasher-0.3.0-source.zip) · [SHA-256](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SHA256SUMS.txt) |
| iOS | [bylinxx / SinjetHUDTool](https://github.com/bylinxx/SinjetHUDTool) · [1.0 Release](https://github.com/bylinxx/SinjetHUDTool/releases/tag/1.0) | 独立车友工具；部分构建似乎会因块验证阻止补图包导入，见[核对范围](hud-flasher.md#ios-车友工具与块校验不通过) |

HUD 刷写器导入 PAK；盒子刷写工具导入 IMG，两者不能混用。Android 工具的版本号不等于 HUD 固件版本，不需要因此更换设备对应的固件。

## U5 / SA0 历史版

以下仅作历史下载与旧源码对照，新的配套使用优先看上表。

| 历史版 | 下载 | 说明 |
| :--- | :--- | :--- |
| U5 R18 | [IMG](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.1.1/2734_26051317.2734.2_HUD_R18.img) | [原说明](../releases/u5-2734-r18.md)，不含R24a的全部扩展和新界面 |
| SA0 231002 R7 | [PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.2.0/mcu_HUDBASA0_231002_R7.pak) | [版本说明](../releases/hud-basa0-231002-r7.md)，已有显示反馈的基础配套包 |
| SA0 230928 R3 | [PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.1.1/mcu_HUDBASA0.pak) | [原说明](../releases/hud-basa0-230928-r3.md)，没有R7底部V2通道 |

R24a IMG：6,570,029字节，SHA-256 `5a50779764cd12f64627442fd8dc61ed0e71103fca1474dc4b7e03d4939fe7fc`。

R7 PAK：4,124,672字节，SHA-256 `bb519e85707aa52cdfd3eb5846359b348f06031f406d1e08bcbb037be62649e9`。

R12 PAK：4,124,672字节，SHA-256 `d35a9f9c27a7af3118286dab0a78883f1b705aa27c5d0390a15a86d2658de9f6`。

CA0 R1 与 FB0 R3 的最新候选和较高版本恢复包单独放在[v0.5.0-rc1](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.5.0-rc1)，不在旧合集 ZIP 中替换文件。
