> **2026-12-12：FB0 201014 R2 暂停刷入。** 已收到卡开机动画、熄火不自动折叠的反馈，并复现新增路线小车控件的非法指针访问。当前 PAK 和包含它的 ZIP 尚未修复。可连接的故障机可按[故障说明与恢复 R1 步骤](../../docs/fb0-r2-boot-issue.md)处理。其余型号不要混刷。

> 当前修复版为 [201016 R2a](../hud-bafb0-r2a/README.md)，已收到 2026-12-16 本次用户实机测试正常的反馈。以下 R2 源码仅保留用于历史核对与负向回归。

# FB0 201014 R2 源码

仅适用于 `HUDBAFB0`，输入为公开的 **201013 R1**，SHA-256：`27358bfb627fbc8cb295a5776e324996bce295ca58e7179762880c5e3f89143d`。保留原代码、资源和启动 RAM 流，新增可写导航页面、底部 V2 三栏及灰蓝路线条。

将 [201013 R1 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.3.0/mcu_HUDBAFB0_201013.pak) 保存为 `inputs/mcu_HUDBAFB0_201013.pak`，安装根目录 `requirements.txt`，准备 Zig 0.13.0，在仓库根目录运行：

```powershell
python src/hud-bafb0-r2/build.py --zig C:/tools/zig/zig.exe
python src/hud-bafb0-r2/verify.py
```

输出 `dist/fb0-r2/mcu_HUDBAFB0_201014_R2.pak`，内部日期及顶层版本 `20201014`。预期 SHA-256：`3c2a485e3805d86398759c8ba99b5869d5015bb0cd40256b155a82d611b25db8`。

同时生成 `mcu_HUDBAFB0_201015_restore_R1.pak`：恢复 R1 功能，供仍可正常连接时回刷，不是原厂包或 Bootloader 救砖包。

- `display.c`：V2 接收、可写页面分配、导航页可见性和进度更新。
- `hooks.s` / `utf8.s`：固定地址入口与 UTF-8 检查。
- `build.py` / `fb_common.py`：校验输入、生成页面、构包及校验头。
- `verify.py` / `native_fixture.py`：执行实际 Thumb 指令，仅模拟内存分配、SPI、GUI调度等设备边界。

运行时一次分配 2392 字节，设置页不显示新增控件；底部文字让出原厂胎压告警与调试显示。原有图标映射、车型/CAN代码保持。离线验证不代替真实刷写与投影显示。
