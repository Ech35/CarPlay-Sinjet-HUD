> **FB0 最新显示修复候选为 [201018 R3](fb0-r3.md)，尚待实机回测。** 旧 R2a 后续发现路线、小车、布局与车速首帧问题；旧 201014 R2 继续停用。CA0 新增 [261127 R1 显示扩展候选](ca0-r1.md)，同样待实机。

# FB0 201016 R2a：修复版与回退

**仅适用于 `HUDBAFB0`。2026-12-16，用户反馈本次实机测试正常，R2a 已由预发布转为正式发布。** 这是针对旧 201014 R2 启动故障的修复版；U6A继续使用现有R3，这次不需要为HUD修复重刷盒子。

## 本次实机反馈

2026-12-16，用户确认“FB0最新版本的测试没有问题”。据此将 **201016 R2a 本次实机测试记为通过**，作为当前 FB0 修复版本。反馈未附逐项测试日志，不把它扩写成所有车型、主题或场景都已逐项验收。[反馈记录](../reports/fb0-r2a-field-feedback-20261216.json)

发布附件保持原字节和原 SHA-256。附件中的“待实机”文字及离线验证 JSON 是 2026-12-12 的发布时快照；最新状态以本页、Release 和反馈记录为准。

## 下载哪一个

| 当前状态或需求 | 下载 |
| :--- | :--- |
| 使用已通过本次实机测试的修复版 | **[201016 R2a PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/mcu_HUDBAFB0_201016_R2a.pak)** |
| 目前在201014 R2，先恢复R1功能 | [201015 恢复R1功能 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/mcu_HUDBAFB0_201015_restore_R1.pak) |
| 已装201016 R2a，再恢复R1功能 | [201017 恢复R1功能 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/mcu_HUDBAFB0_201017_restore_R1.pak) |
| 查看或重建修复程序 | [源码ZIP](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/FB0_201016_R2a_Source.zip) · [仓库源码](../src/hud-bafb0-r2a/README.md) |
| 核对下载文件 | [SHA-256清单](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/SHA256SUMS.txt) · [离线验证摘要](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/FB0_R2a_VALIDATION_zh-CN.json) |

201015低于201016，安装R2a后需要回R1功能时应选201017。恢复包保留R1完整图标，关闭盒子的底部文字和路线进度后使用。它们不是原厂包，也不是无法连接时的Bootloader救砖包。

## 刷写和检查

1. 在刷写器或车载助手确认完整模块号为HUDBAFB0，记录现有版本；停车并保持稳定供电。
2. 暂时关闭盒子自动转发/连接，退出其他占用HUD蓝牙的软件。
3. 用[安卓刷写器](hud-flasher.md)导入选定PAK，按“传输 → 文件就绪 → 确认安装”完成，安装期间不要断电。蓝牙可连接不代表安装已经完成。
4. 完成后退出刷写器，给HUD完整断电重启；检查能否退出开机动画，再重连核对内部版本：R2a为`20201016`，两个恢复包分别为`20201015`、`20201017`。
5. 先检查原有仪表与导航，再按[U6A R3配套设置](fb0-r2-u6a-r3.md)检查底部三栏、路线进度、结束导航清除和进入菜单隐藏。
6. 确认车辆正常熄火后，HUD能否恢复自动折叠。反馈请注明PAK版本、HUD主题、开机/折叠结果和显示照片；分享日志前去除行程与设备标识。

## 修复了什么

旧R2只为路线小车分配8字节图片样式，原厂绘制器还会读取`+8`处的4字节节点指针，将后续页面数据误读成地址。R2a补齐12字节并清零指针；六个新增控件初始隐藏，在有效导航数据到来后按需显示。

灰/蓝路线条使用原厂通用绘图能力；小车图片从SA0固件复用并新增到FB0资源包。原厂CAN、折叠控制、启动RAM流及R1图标保持。本次未加入时钟、消息弹窗或自动启停。

原厂整页绘制测试稳定复现旧R2非法读，R2a 四套主题表的初始隐藏和有效显示场景通过。还检查了392条包记录、1024图标组合、1256项UTF-8输入；公开源码ZIP解压重建与PAK逐字节一致。这些是发布时的离线检查；2026-12-16 另收到用户实机测试通过的反馈，见下文。

R2a PAK共3,227,648字节，SHA-256：

`45b15b9567fc6d1715cdc32117af502d32f6d54a350749d6beb0af7d1344b793`

旧201014 R2继续暂停刷入。历史Release及ZIP保持原文件，避免把历史附件误认为已替换的修复版。

[故障原因与证据](fb0-r2-boot-issue.md) · [v0.4.1 Release](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.4.1) · [按型号下载](versions.md)
