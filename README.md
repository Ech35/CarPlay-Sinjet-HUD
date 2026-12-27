> **[悦联联动恢复候选 · SA0 R12a / CA0 R1a](docs/hud-legacy-link.md)**　中后期改款车型请自行测试。 [下载与校验](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/hud-legacy-link-rc1)

> **FB0 最新显示修复候选为 [201018 R3](docs/fb0-r3.md)，尚待实机回测。** 旧 R2a 后续发现路线、小车、布局与车速首帧问题；旧 201014 R2 继续停用。CA0 新增 [261127 R1 显示扩展候选](docs/ca0-r1.md)，同样待实机。

<div align="center">

# CarPlay → Sinjet HUD

**让熟悉的 HUD，接上你的 CarPlay 导航。**

转向 · 距离 · 道路文字 · 车道引导

[按型号下载固件](docs/versions.md)　·　[HUD 刷写器 APK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SinjetHUD-Flasher-0.3.0.apk)　·　[使用教程](docs/README.md)　·　[参考与致谢](docs/references.md)

<img src="assets/project-cover.webp" width="100%" alt="手绘封面，展示无线盒子将 CarPlay 导航发送到信界 HUD" />

</div>

## 当前候选：CA0 扩展与 FB0 显示修复

**[v0.5.0-rc1 候选下载](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.5.0-rc1)**：两型号均已离线验证，尚待实机。旧版附件保留，恢复包只用于恢复旧功能。

| 型号 | 主固件 | 说明与源码 |
| :--- | :--- | :--- |
| `HUDBACA0` | **[261127 R1](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/mcu_HUDBACA0_261127_R1.pak)** | [原生基础、三栏及配套](docs/ca0-r1.md) · [源码](src/hud-baca0-r1/README.md) |
| `HUDBAFB0` | **[201018 R3](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/mcu_HUDBAFB0_201018_R3.pak)** | [路线、零车速与布局修复](docs/fb0-r3.md) · [源码](src/hud-bafb0-r3/README.md) |

盒子继续使用原 U6A R3 / U5 R24a。U6A 没有校时和7/8车道消息生产端，CA0 自带控件也不会自动获得该数据。

## 既有下载合集

**[FB0 201016 R2a 修复版 v0.4.1](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.4.1)** 已收到用户实机测试通过的反馈，现为正式发布。[v0.4.0 合集](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.4.0)继续提供U6A R3、U5 R24a、SA0 R12和安卓刷写器；其中旧FB0 R2暂停刷入，旧ZIP内的R2也不要刷。

[U5 R24a + SA0 R12使用整包](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/U5_R24a_SA0_R12_Usage.zip) · [完整源码与教程ZIP](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/CarPlay-Sinjet-HUD-v0.4.0.zip)。R12新字号仍待实屏验收，旧版文件全部保留。

## 按手里的设备开始

- **我有路先行 U5 或 U6A，想直接用。** 按项目号选固件，只刷盒子，HUD 保留原厂固件。[核对型号并下载](docs/versions.md) · [跟着步骤刷写、连接和测试](docs/quick-start.md)
- **我的 HUD 已能导航，想补全图标。** 核对信界模块号后，选择对应的补图固件。[查看补图教程](docs/hud-upgrade.md)
- **我用其他品牌盒子，想复刻。** 先检查盒子能取得结构化路引、使用 BLE 连接 HUD，再复用导航转换核心。[适配教程和资料包](docs/box-porting.md)

## 用手机直接刷写 HUD

**[下载安卓刷写器 0.3.0](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SinjetHUD-Flasher-0.3.0.apk)** · [六步刷写教程](docs/hud-flasher.md) · [源码包](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SinjetHUD-Flasher-0.3.0-source.zip) · [SHA-256](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SHA256SUMS.txt)

安卓 6.0+ 可直接导入对应型号的 PAK，经蓝牙传输、确认安装，再重连核对版本；不必先配置 QX 或自建下载站。它给 HUD 刷 PAK，盒子的 IMG 仍用路先行工具。

iPhone 用户可参考车友 [bylinxx/SinjetHUDTool](https://github.com/bylinxx/SinjetHUDTool)；部分构建有历史块表兼容性反馈，见[版本与校验说明](docs/hud-flasher.md#ios-车友工具与块校验不通过)。

CA0 车友补图固件已有[独立备份与来源说明](docs/ca0-261126-backup.md)，下载不再只依赖上游链接。U6A R3 与 SA0 的通道兼容范围见[对照说明](docs/u6a-sa0-compatibility.md)。

## 显示效果示意

![手绘显示示意。地图和 HUD 都显示左转 100 米](assets/docs/display-example.webp)

图中用「左转 100 米」说明地图提示与 HUD 的对应关系。项目实测中，HUD 已通过左转 100 米的固定显示与清屏测试。

## 导航怎么到达 HUD

![原理手绘图。iPhone 将导航数据交给盒子，盒子转换后通过蓝牙把左转 100 米发给 HUD](assets/docs/data-flow.webp)

1. **iPhone 发送路引**。在 CarPlay 中开始导航后，支持的地图会发送当前动作和距离等结构化信息。
2. **盒子选出当前提示**。它把路线、动作和车道更新合并，再映射成信界 HUD 能识别的动作编号、文字和车道数据。
3. **HUD 按指令显示**。盒子通过蓝牙发送转换结果。图中的「左转 100 米」就是一次显示示例。

更多细节见[架构说明](docs/architecture.md)。

## 先认型号，再选版本

| 设备 | 必须匹配的标识 | 本次版本 | 状态 |
| :--- | :--- | :--- | :--- |
| **路先行 U6A** | `ly8952` · `26052617.8952.1` | **[R3](docs/fb0-r2-u6a-r3.md)** | 新增显示离线通过、待实机；R2c已验证基线保留 |
| **路先行 U5** | `ly2734` · `26051317.2734.2` | **R24a · 最新界面版** | 有实际运行日志，扩展显示配套 SA0 R7及后续 |
| **信界 FB0** | `HUDBAFB0` | **[201018 R3 候选](docs/fb0-r3.md)** | 显示修复待实机；旧 R2a 有后续显示问题，R2停用 |
| **信界 SA0** | `HUDBASA0` | **[231010 R12](docs/sa0-r12.md)** | 内部 `20231010`；新字号离线通过、待实屏，R11启停已有反馈；R7保留 |
| **信界 CA0** | `HUDBACA0` | **[261127 R1 候选](docs/ca0-r1.md)** | 继承 bylinxx 补图，显示扩展待实机；[原261126](docs/ca0-261126-backup.md)保留 |

> 刷写前核对项目号、底包版本和HUD模块号。U5选R24a；SA0最新为R12，基础显示也可保留已兼容的R7；FB0 R2暂停刷入；FB0 显示修复候选选 R3，保留R1时关闭底部文字、路线进度。U6A只需原有功能可保留R2c。CA0外部包不能当作SA0拓展包。

[按型号下载可直接刷写的成品固件](docs/versions.md)，并对照[文件名与 SHA-256 清单](releases/manifest.json)。用于 HUD 适配的原厂底包见[信界 HUD 原厂固件存档](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/sinjet-hud-stock-20261127)。

## FB0 历史启动修复：201016 R2a

后续发现显示问题，当前可回测[201018 R3候选](docs/fb0-r3.md)。下列2026-12-16反馈仅保留为当时记录，不代表后续所有显示场景均通过。

**[下载 R2a PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/mcu_HUDBAFB0_201016_R2a.pak)** · [版本说明](releases/hud-bafb0-201016-r2a.md) · **[使用与回退](docs/fb0-r2a.md)** · [构建源码](src/hud-bafb0-r2a/README.md) · [源码 ZIP](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/FB0_201016_R2a_Source.zip)

修复旧R2路线小车图片结构缺少4字节节点指针的问题；新增控件初始隐藏。原厂整页绘制回放已复现旧版故障，R2a 的四套主题表、三栏文字和灰蓝绘制请求离线通过。**2026-12-16，用户反馈“FB0最新版本的测试没有问题”**，本次实机测试记为通过；[验证范围](docs/validation.md)分别保留离线检查和实机反馈。

目前在201014 R2、想先恢复R1功能，可选[201015恢复包](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/mcu_HUDBAFB0_201015_restore_R1.pak)；已经安装R2a再回R1功能，选[201017恢复包](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/mcu_HUDBAFB0_201017_restore_R1.pak)。回R1后关闭底部文字和路线进度，完整图标保留。旧R2与含它的历史ZIP继续保留故障警示。

U6A继续使用[现有R3 IMG](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/8952_26052617.8952.1_HUD_R3.img)，这次HUD修复无需重刷盒子。顶部六种文字、底部三栏和路线设置见[配套教程](docs/fb0-r2-u6a-r3.md)。

<img src="assets/docs/u6a-r3-management.png" width="350" alt="U6A R3管理页离线预览，真实HTML与模拟状态，非实车照片" />

## SA0最新：R12巡航字号与启停功能

**[下载R12 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/mcu_HUDBASA0_231010_R12.pak)** · [版本变化](releases/hud-basa0-231010-r12.md) · **[使用与设置](docs/sa0-r12.md)** · [可重建源码](src/hud-sa0-r12/README.md) · [源码ZIP](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/SA0_R12_Source.zip)

标准/BM的巡航数字改为20像素，两位与三位统一；MI保持24像素。路线、时钟、底部三栏和R11启停控制保持。启停菜单默认关闭，按需开启；R11已有正常使用反馈，R12新字号尚待实屏确认。

![巡航24与20像素比例示意，非实机截图](assets/docs/cruise-font-comparison.png)

上图为GPT根据原厂图标参考生成的比例示意，非精确像素测量图。公开源码已在干净环境从公开R7重建出与交付包相同的R11/R12哈希。

## U5配套显示：R24a + SA0 R7及后续

**[下载 U5 R24a](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.2.0/U5_2734_R24a.img)** · **[下载 SA0 R7](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.2.0/mcu_HUDBASA0_231002_R7.pak)** · [完整使用包](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.2.0/U5_R24a_SA0_R7_Usage.zip) · **[开启功能教程](docs/u5-r24a-sa0-r7.md)**

R7 支持当前 U5 已实现的全部显示通道：完整转向图标、顶部六种文字模式、底部行程三栏、时钟校准、灰／蓝路线进度，以及完整 7/8 车道组的短提示。三栏示例：**`9min` ｜ `19:33` ｜ `4.4km`**。

只用原厂 HUD 仍可走简单方式；确认 SA0 已刷 R7 后再打开相应扩展开关。此处新增能力针对 U5 R24a，不能自动当作 U6A R2c／FB0 已支持。旧版下载和教程继续保留在[版本页](docs/versions.md)。

## 接通后能做什么

| 导航显示 | 连接与维护 |
| :--- | :--- |
| 当前动作与下一次转向距离 | 保存 HUD 设备与自动转发开关 |
| 动作描述优先，兼顾前方与当前道路 | CarPlay 就绪后由后台恢复连接 |
| 按车道编号排序，最多显示六条 | 蓝牙断链诊断与重连处理 |
| 兼容图标表与完整图标表切换 | 诊断记录与正常导航独立运行 |

<details>
<summary><strong>查看显示规则与已知边界</strong></summary>

- 当前动作由路线中的动作索引决定，不把 Apple 地图后续左转提前显示为当前动作。
- 单行文字依次选择动作描述、`前方：下一道路`、`当前：当前道路`，不从描述里强行截取道路名。
- 超过六条车道时选择连续六条并优先覆盖推荐车道；车道标志不等于收到完整车道组。
- 有效导航约每秒重发显示；快速更新采用最新状态。显示刷新不等于地图每秒一定发送新数据。
- 关闭诊断日志不应影响导航、设置恢复或自动连接。实验性的蓝牙心跳开关已移除。
- 蓝牙超时断链曾出现，快速重连改善体验不等于根因全部解决。

</details>

## 从等待连接到导航显示

<p align="center"><img src="assets/docs/waiting.webp" width="740" alt="手绘等待连接场景，车机屏幕等待 iPhone 连接" /></p>

先让 iPhone 接上 CarPlay，再在盒子管理页搜索自己的 HUD。连接后可以用固定转向和车道测试核对屏幕。上图为等待连接示意，具体操作见[简单方式教程](docs/quick-start.md)。

## 按你关心的内容继续

| 我想…… | 从这里开始 |
| :--- | :--- |
| 让自己的 HUD 先显示导航 | [教程入口](docs/README.md) · [简单方式](docs/quick-start.md) |
| 下载原厂盒子固件及刷写工具 | [路先行下载与刷写](docs/luxianxing-flashing.md) |
| 在其他品牌盒子上复刻 | [适配流程与所需文件](docs/box-porting.md) |
| 开启U5时钟、底部三栏、路线进度等扩展 | [R24a配套显示](docs/u5-r24a-sa0-r7.md) · [SA0 R12与启停设置](docs/sa0-r12.md) |
| 用安卓手机导入 HUD 固件并刷写 | [刷写器下载与六步教程](docs/hud-flasher.md) |
| 为FB0/U6A开启底部三栏与路线进度 | [配套升级教程](docs/fb0-r2-u6a-r3.md) |
| 为 FB0 补齐转向图标 | [HUD 补图](docs/hud-upgrade.md) · [扩展编号](src/hud-icons-r3/icon_ids.h) |
| 看懂结构化导航与转换 | [架构说明](docs/architecture.md) · [源码索引](src/README.md) |
| 编译、测试或适配其他型号 | [构建说明](docs/build.md) · [验证范围](docs/validation.md) · [构建工具容器](docs/toolkit.md) |
| 自建下载站、配置 QX | [配置教程](docs/hosting.md) · [示例配置](examples/upgrade.json) |
| 报告问题或贡献改进 | [常见问题](docs/troubleshooting.md) · [贡献说明](CONTRIBUTING.md) |

## 参考、署名与许可

感谢 **LuKa / mib2q-carplay-rgi** 的路线引导解析工作，以及研究中参考的 **KidMixer / mazda-carplay-hud**、**ludwig-v**、**node-CarPlay**、**DiPlay** 和 **Srysfu 的刷写工具**。

[参考项目与致谢](docs/references.md) 按“实际复用 / 研究参考 / 工具”说明各自作用；复用代码保留原版权、固定提交与许可证，不能用一句“感谢”替代许可义务。完整固件包含厂商组件，公开附件前需确认其再分发许可；源码的 GPL 声明不覆盖原厂程序与图像。

**[GPL-3.0-or-later](LICENSE)** · [第三方声明](THIRD_PARTY_NOTICES.md) · [隐私与反馈](SECURITY.md)

<sub>独立适配项目，非 Apple、信界或盒子厂商的官方产品。公开问题反馈前请删除行程与设备标识。</sub>
