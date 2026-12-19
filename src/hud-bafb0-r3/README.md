# HUDBAFB0 201018 R3 可重建候选源码

**离线检查通过，尚待实机回测。** 对应 v0.5.0-rc1；本目录不包含其他型号的固件。

FB0 修复圆头路线与小车移动、绘制提交/重试、车速首帧和布局；卡进度与低速偏移仍需故障机回测。

## 输入与构建

从下列公开附件取得输入，保存到仓库根目录 `inputs/`。完整 Source ZIP 已自带输入，适合离线重建；ZIP 和本 Git 目录的测试组织路径不同。

- [FB0 201013 R1](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.3.0/mcu_HUDBAFB0_201013.pak)，文件名 `mcu_HUDBAFB0_201013.pak`，SHA-256 `27358bfb627fbc8cb295a5776e324996bce295ca58e7179762880c5e3f89143d`。
- [FB0 201016 R2a](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.1/mcu_HUDBAFB0_201016_R2a.pak)，文件名 `mcu_HUDBAFB0_201016_R2a.pak`，仅用于对照，SHA-256 `45b15b9567fc6d1715cdc32117af502d32f6d54a350749d6beb0af7d1344b793`。

Python 3.12、Zig 0.13.0，从仓库根目录执行：

```powershell
python -m pip install -r src/hud-bafb0-r3/requirements.txt
python src/hud-bafb0-r3/build.py --zig C:/tools/zig/zig.exe
python src/hud-bafb0-r3/tests/verify_r3.py
```

输出 `dist/fb0-r3/mcu_HUDBAFB0_201018_R3.pak`，SHA-256 应为 `883122c0d84cafb83d651eabe59514279bf8b823000155ba7f307fb121f13bf7`。

[完整源码ZIP](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/FB0_201018_R3_Source.zip) · [使用与恢复](../../docs/fb0-r3.md)

构建会生成较高版本号的功能恢复包，仅需要恢复旧功能时使用，不是主包之后必刷的一步。原厂/第三方组件的许可不因本仓库许可改变。
