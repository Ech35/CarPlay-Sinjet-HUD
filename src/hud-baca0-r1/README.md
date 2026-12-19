# HUDBACA0 261127 R1 可重建候选源码

**离线检查通过，尚待实机回测。** 对应 v0.5.0-rc1；本目录不包含其他型号的固件。

CA0 沿用 bylinxx 原补图和原生时钟/路线/消息基础，增加 V2 三栏并调整布局。

## 输入与构建

从下列公开附件取得输入，保存到仓库根目录 `inputs/`。完整 Source ZIP 已自带输入，适合离线重建；ZIP 和本 Git 目录的测试组织路径不同。

- [原 bylinxx 261126 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-baca0-261126-backup/mcu_HUDBACA0_261126.pak)，文件名 `mcu_HUDBACA0_261126.pak`，SHA-256 `01c94418d62952c3623261897c83d72b13f7077820eb2f6aeec208f9b5784b2f`。

Python 3.12、Zig 0.13.0，从仓库根目录执行：

```powershell
python -m pip install -r src/hud-baca0-r1/requirements.txt
python src/hud-baca0-r1/build.py --zig C:/tools/zig/zig.exe
python src/hud-baca0-r1/tests/verify.py
python src/hud-baca0-r1/tests/verify_features.py
```

输出 `dist/ca0-r1/mcu_HUDBACA0_261127_R1.pak`，SHA-256 应为 `f43a13e9a01c8916542e36a2ab5bf03f76a3940efc5571311077b8f71f9d2ea3`。

[完整源码ZIP](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/CA0_261127_R1_Source.zip) · [使用与恢复](../../docs/ca0-r1.md)

构建会生成较高版本号的功能恢复包，仅需要恢复旧功能时使用，不是主包之后必刷的一步。原厂/第三方组件的许可不因本仓库许可改变。
