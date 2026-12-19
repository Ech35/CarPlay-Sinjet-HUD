# CA0 261126：车友补图固件原文件备份

**适用型号：`HUDBACA0`。这是 bylinxx / SinjetHUDTool 1.0 随附固件的原文件备份，不是本项目重新制作的新版本。**

[下载 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-baca0-261126-backup/mcu_HUDBACA0_261126.pak) · [独立备份 Release](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/hud-baca0-261126-backup) · [校验清单](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-baca0-261126-backup/SHA256SUMS.txt) · [手机刷写教程](hud-flasher.md)

## 来源与版本

| 项目 | 信息 |
| :--- | :--- |
| 原作者 / 项目 | [bylinxx / SinjetHUDTool](https://github.com/bylinxx/SinjetHUDTool) |
| 原始发布 | [1.0 Release](https://github.com/bylinxx/SinjetHUDTool/releases/tag/1.0) |
| 已保存的源码标签提交 | `900ff28faca899273217184b5260f48588aec7ef` |
| 原压缩包内路径 | `SinjetHUDTool-1.0/Rom/mcu_HUDBACA0_261126.pak` |
| 内部模块号 | `HUDBACA0` |
| 内部版本 / 顶层版本 | `20261126`，简称 `261126` |
| 文件大小 | **4,587,520 字节**，约 4.38 MiB |
| SHA-256 | `01c94418d62952c3623261897c83d72b13f7077820eb2f6aeec208f9b5784b2f` |
| 本仓库操作 | 原样备份；没有修改版本、程序、图片或校验头 |

保留原作者链接用于署名和来源追溯。本仓库提供独立下载，不依赖原项目链接当前能否打开，也不据此断言原项目删除的原因。内部日期是原项目设置的版本号，不应当成信界原厂的发布时间。

## 能用到哪些功能

这是 CA0 的导航动作图标补充方案。此前代码核对可见新增动作 40–85 的资源路径和绘制兼容处理；可按盒子说明启用完整转向图标，再核对实际动作。

本备份没有移植本项目 SA0/FB0 的后续功能：**时钟校准、底部 V2 三栏、整体路线进度、7/8 车道消息提示及启停扩展**不能因为这份补图包就视为已经适配。这里说的是本项目的扩展支持，不是断言 CA0 原厂完全没有相关素材或能力。

此 PAK 仅供 `HUDBACA0`，不能刷到 `HUDBASA0` 或 `HUDBAFB0`。盒子 IMG 和 HUD PAK 分别按各自型号选择。

## 刷写与验证范围

1. 在配套助手或刷写器中读取完整模块号，确认是 `HUDBACA0`，并记录当前版本。
2. 下载本页 PAK，用[安卓 HUD 刷写器](hud-flasher.md)导入并核对型号、目标版本和文件完整性。需要保留稳定供电，并退出占用 HUD 蓝牙的其他应用。
3. 按“传输 → 文件就绪 → 确认安装 → 重连核对版本”完成；传输完成不等于已经安装。
4. 重连核对 `20261126`，停车检查开机、菜单和导航图标；版本过高时不要直接降级。

本次已重新核对：与本地保存的原项目 ZIP 内固件逐字节一致，**625 条记录头部及 MD5、1120 个顶层块校验槽全部通过**。这不是本次实机刷写或每个导航动作的实屏验收，也不提供新的速度或车型兼容性承诺。

本次仅备份该 PAK、来源说明和校验信息，没有重新发布第三方 IPA 或源码 ZIP。原厂程序、原图及第三方修改的权利仍归各自权利方，不因本仓库 GPL 声明改变。

[型号与版本](versions.md) · [来源与致谢](references.md) · [完整性报告](../reports/ca0-261126-backup.json)
