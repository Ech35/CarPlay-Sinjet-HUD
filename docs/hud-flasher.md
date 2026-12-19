# 用手机给信界 HUD 刷写固件

[返回 HUD 补图教程](hud-upgrade.md) · [下载刷写器 APK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SinjetHUD-Flasher-0.3.0.apk) · [发布说明](../releases/hud-flasher-v0.3.0.md)

**安卓手机可以直接导入 `.pak`，通过蓝牙刷写，不需要先搭建下载站或配置 QX。** 这是给信界 HUD 使用的工具；路先行盒子的 `.img` 仍用[盒子刷写工具](luxianxing-flashing.md)。

## 按手机选择工具

| 手机与方法 | 下载 | 使用范围 |
| :--- | :--- | :--- |
| **Android 6.0 及以上：信界 HUD 刷写器 0.3.0** | **[APK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SinjetHUD-Flasher-0.3.0.apk)** · [源码包](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SinjetHUD-Flasher-0.3.0-source.zip) | 本地 PAK、远程清单/直链、校验缓存、蓝牙传输、手动确认安装和重连核验 |
| iPhone：车友 bylinxx 的 **SinjetHUDTool** | [项目](https://github.com/bylinxx/SinjetHUDTool) · [1.0 Release](https://github.com/bylinxx/SinjetHUDTool/releases/tag/1.0) | 独立的车载助手替代应用，提供本地刷写；该 Release 的 IPA 未签名，安装方式按原项目说明。注意下方块校验兼容性说明 |
| 原车载助手配合 QX / 自建站 | [原方法](hosting.md) | 需要配套助手能正常查询升级；作为备用方法保留 |

安卓刷写器面向使用相同信界 BLE／`0x3A` 本地升级协议的设备。能解析多型号 PAK，不代表任意设备或跨型号刷写都可用。SA0 是 `HUDBASA0`，FB0 是 `HUDBAFB0`，必须完整对应。

本次SA0成品为[原版R7](u5-r24a-sa0-r7.md)，内部20231002。若设备当前版本更高，工具会阻止直接降级；不要为配套新版盒子而强行刷回较低日期。已有兼容功能可保留，恢复需求另行核对。

## 开始前准备

1. 从[型号与版本页](versions.md)取得与 HUD 内部模块号匹配的 `.pak`，先完整下载到手机。
2. 安装上面的 APK。若系统询问，允许当前下载/文件应用安装这个来源的应用。
3. 停车并保持 HUD 稳定供电，退出车载助手、其他刷写器；临时关闭盒子的自动转发或断开它与 HUD 的连接，避免抢连。
4. 开启安卓手机蓝牙，并按下表授予权限。

| 系统 | 搜索、连接需要什么 |
| :--- | :--- |
| Android 12 及以上 | 允许“附近设备”的扫描和连接权限 |
| Android 6–11 | 允许定位权限，并打开系统定位开关；这是该系统蓝牙扫描的条件 |
| Android 13 及以上的通知提示 | 通知用于前台连接状态；拒绝通知不等于蓝牙权限缺失 |

刷写期间应用自动常亮，并使用前台连接服务；不用另外设置常亮开关。0.3.0 已取消手动“稳妥／平衡／高速”档位，按设备能力自动选择传输方式。

## 六步完成刷写

| 步骤 | 操作 | 进入下一步前核对 |
| :--- | :--- | :--- |
| **1 · 连接** | 搜索 HUD，选择自己的设备并连接 | 应用读出内部模块号和当前版本 |
| **2 · 导入** | 选择本地 `.pak`，也可以使用之前已校验的缓存 | 固件内部模块号与设备一致，目标版本和内容校验正常 |
| **3 · 传输** | 点击“开始传输固件”，确认本轮文件 | 保持连接，让 HUD 主动请求数据 |
| **4 · 等待就绪** | 等待设备回报文件已就绪 | 不能只凭发送进度猜测完成；进度回退或跳动可能是设备进入新阶段 |
| **5 · 安装** | 应用开放按钮后，点击“确认安装并重启 HUD” | 保持供电，等待安装、重启；断开蓝牙不自动算成功 |
| **6 · 核验** | 重新连接同一台 HUD | 核对模块号和目标版本，再检查实际显示；同版本重刷还要结合实屏判断 |

**日常刷写只选择本次主 PAK。** 如果固件作者另附“恢复包”，它是需要恢复功能时才使用的文件，不是主包之后必须再刷的一步。

已导入或缓存的固件可以离线传输，日志也能离线导出。只有读取远程清单、下载固件需要互联网。导入缓存不代表已经开始传输或安装。

如果中断，重新连接同一台设备，选回同一份完整 PAK，按界面提示重新开始；哪些记录可以跳过由 HUD 决定，不能承诺固定偏移的断点续传。

## 远程更新清单：可选

也可以在应用里填写自己控制的 JSON 清单 URL，或直接填写固件下载地址。[清单示例与填写说明](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/MANIFEST_EXAMPLE_zh-CN.txt)提供可复制样例。

`vcode` 使用 PAK 内完整版本，如 `20230928`；`md5` 是实际下载的整份 PAK 的 MD5，`url` 指向真实二进制文件。清单不能返回登录页面或 HTML 中转页。读取清单只负责下载、校验，不会自动刷写。

## iOS 车友工具与“块校验不通过”

[bylinxx/SinjetHUDTool](https://github.com/bylinxx/SinjetHUDTool) 是车友制作的独立 iOS 工具。这里保留作者项目和 [1.0 Release](https://github.com/bylinxx/SinjetHUDTool/releases/tag/1.0) 链接，不重新分发第三方 IPA。其附带的 CA0 261126 PAK 已[按原文件独立备份](ca0-261126-backup.md)，仅适用于 HUDBACA0，不用于 SA0／FB0。

> **兼容性提醒：车友曾反馈，某些构建在导入本项目 SA0 补图 PAK 时似乎会因块验证而停在“完整性预检未通过”。反馈截图中的 MD5 和头部错误为 0，块错误为 321；当时未提供确切的 IPA 构建版本。** 这不应直接解释为整份固件内容已经损坏，也不能据此说所有版本都不能刷写。

截至 2026-12-08，核对 **1.0 标签对应源码**可见：它对每个 4 KiB 块计算逐字节累加校验，并要求 `blockErrorCount == 0` 才通过结构预检；原厂 `0xFE` 占位已经单列兼容。依据为 [PakValidator.swift](https://github.com/bylinxx/SinjetHUDTool/blob/900ff28faca899273217184b5260f48588aec7ef/App/SinjetHUDTool/Core/PakValidator.swift#L106-L129) 和 [UpgradeModels.swift](https://github.com/bylinxx/SinjetHUDTool/blob/900ff28faca899273217184b5260f48588aec7ef/App/SinjetHUDTool/Models/UpgradeModels.swift#L74-L83)。

对本仓库已公开的 **SA0 230928 R3** 样本按这段算法复现，得到 **321 处非 `0xFE` 块差异，另有 232 处 `0xFE` 占位**；20 个顶层记录的内容 MD5 和头部校验均通过。样本 MD5 是 `d7441ee48019ab59bad4b44c52c89a21`，可与[公开固件清单](../releases/manifest.json)对应。这是源码算法复现，不是实际运行该 IPA 的刷写测试。

安卓版对历史块表保留诊断，**不会仅因这类块表差异阻止导入**；但仍检查记录头、各级内容 MD5、型号、版本和边界，并正常回复传输中 HUD 请求的区间 MD5。历史块表诊断和传输协议的区间摘要是两回事。

遇到这类提示，先核对文件是否完整、SHA-256 是否对应，以及错误是否只剩历史块表。使用原项目已修正的构建，或在安卓手机上使用本页工具；不要直接删除所有 MD5／型号／版本检查。后续 iOS 版本是否调整，以原作者说明和实际构建为准。

## 版本、速度与验证范围

| 项目 | 本次公开内容 |
| :--- | :--- |
| 安卓版本 | `0.3.0`，`versionCode=3`，包名 `cn.sinjet.hudflasher` |
| 安装包 | 930,607 字节，保持原有签名；与 0.2.0 同签名，可覆盖升级 |
| SHA-256 | `0757a704f709487d754ad99665a24663e3f69bd282b30a10fc19622dc913c022` |
| 自动传输 | 单个 GATT 操作串行提交，按设备能力选择写入方式；重复请求时自动回退 |
| 速度显示 | 实际速度、平均速度、已用时间与预计剩余；设备声明的参数不等于实测速度 |
| 验证 | 现成 APK 的版本和 v1/v2/v3 签名已核对；协议、样本、权限、下载和 GATT 边界有离线测试；后续已有项目作者使用 0.3.0 在 SA0 上刷写成功的反馈 |

单台设备的成功和提速反馈不代表所有手机、HUD 型号都已实测。[校验清单](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SHA256SUMS.txt)可核对 APK 和源码包。

源码包提供 Android 工程和测试代码，不包含签名私钥或测试固件。自行构建需要 JDK 17、Gradle 8.10.2、Android SDK 35，并使用自己的密钥签名；不会取得原 APK 的覆盖升级签名。

[常见问题](troubleshooting.md) · [参考与致谢](references.md) · [HUD 补图](hud-upgrade.md)
