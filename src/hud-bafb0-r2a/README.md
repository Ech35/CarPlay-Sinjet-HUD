# FB0 201016 R2a：启动故障修复版

仅HUDBAFB0，**离线验证通过，并已收到 2026-12-16 用户本次实机测试正常的反馈**。旧201014 R2暂停刷入。

R2的小车图片样式仅分配8字节，原厂读取+8处节点指针后误用后续页面数据。R2a补足12字节并将指针清零；六个新控件初始隐藏。原厂CAN、折叠、启动RAM及R1图标保持。

将公开[201013 R1 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.3.0/mcu_HUDBAFB0_201013.pak)存到`inputs/mcu_HUDBAFB0_201013.pak`。输入SHA-256：`27358bfb627fbc8cb295a5776e324996bce295ca58e7179762880c5e3f89143d`。

安装根目录requirements.txt，准备Zig 0.13.0，从仓库根目录运行：

```powershell
python src/hud-bafb0-r2a/build.py --zig C:/tools/zig/zig.exe
python src/hud-bafb0-r2a/verify.py
```

输出`dist/fb0-r2a/mcu_HUDBAFB0_201016_R2a.pak`，内部/顶层版本均20201016。SHA-256应为`45b15b9567fc6d1715cdc32117af502d32f6d54a350749d6beb0af7d1344b793`。同时生成201017恢复R1功能PAK。

## 完整原厂页面绘制回归

这是补充的关键检查，覆盖原厂的图片节点遍历和文本查找；堆分配、最终像素绘制/图像输出边界为模拟。不会连接HUD或车辆。

额外将[已知有故障的旧R2](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/mcu_HUDBAFB0_201014_R2.pak)保存为`inputs/mcu_HUDBAFB0_201014_R2.pak`，**仅用于负向回归，勿刷入**，再执行：

```powershell
python src/hud-bafb0-r2a/verify_native_render.py
```

测试先要求旧R2实际触发非法读，再要求R2a在四套主题表的初始隐藏和有效显示场景均通过。完整[Source ZIP](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/FB0_201016_R2a_Source.zip)已经附有R1输入及只读旧R2程序夹具，解压后的测试入口是`python tests/verify_native_render.py`，无需另下载旧R2 PAK。

发布源码 ZIP 保持原字节，内附 README 与验证 JSON 是发布时快照；最新实机状态见[反馈记录](../../reports/fb0-r2a-field-feedback-20261216.json)。本次状态更新不改变构建结果或 PAK 哈希。

[使用与回退](../../docs/fb0-r2a.md) · [故障说明](../../docs/fb0-r2-boot-issue.md) · [v0.4.1 Release](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.4.1)
