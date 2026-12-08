# SA0 R12 构建源码

仅适配 **HUDBASA0**。入口是 [build.py](build.py)，不依赖作者桌面目录、历史日志、审核表或私人仓库。

本目录以公开的 **SA0 231002 R7 PAK** 为输入：先从 C/汇编和无损初始化数据编码器重建 R11，再追加 R12 的 20 像素巡航文字补丁。两个阶段都核对公开成品 SHA-256。R7 中原厂代码、资源及既有显示扩展作为外部基线保留，不宣称提供厂商全部程序的源码。

```sh
python -m pip install -r requirements.txt
python -B src/hud-sa0-r12/build.py --zig /path/to/zig --verify
```

Windows 示例：

```powershell
python -B src/hud-sa0-r12/build.py --zig C:/tools/zig/zig.exe --verify
```

输入默认是 `inputs/sa0-r7.pak`，也可用 `--input` 指定。需要 **Zig 0.13.0**；输入来源与指纹见[构建说明](../../docs/build.md#sa0-r12)。脚本不会自动下载固件。全部中间 ELF、程序、PAK 和本机报告写入忽略目录 `dist/sa0-r12/`。

| 源码 | 用途 |
| :--- | :--- |
| [istop.c](istop.c)、[hooks.s](hooks.s) | R11 的启停策略、菜单、原生钩子及初始化数据解码；R12保留这段机器码 |
| [boot_codec.py](boot_codec.py)、[ram_codec.py](ram_codec.py) | 初始化数据的无损编码与原格式解码，不改变RAM地址 |
| [stage_r11.py](stage_r11.py) | 从指纹锁定的R7重建R11，并检查修改范围和PAK校验 |
| [cruise.c](cruise.c)、[stage_r12.py](stage_r12.py) | 标准/BM巡航20像素私有样式，保留MI、路线和底部三栏布局 |
| [tests/verify_controller.py](tests/verify_controller.py) | 42组原有启停/菜单/启动/取消边界的原始指令回放 |
| [tests/verify_layout.py](tests/verify_layout.py) | 三主题、256个数值、3003个动态路线位置和PAK完整性核对 |

可调整项已在C文件注释中标出。修改后应重新审查二进制修改范围、布局和车辆行为；不能跳过固定输入或指令断言来适配其他型号。

输出 `dist/sa0-r12/mcu_HUDBASA0_231010_R12.pak`，内部版本 `20231010`。

SHA-256：`d35a9f9c27a7af3118286dab0a78883f1b705aa27c5d0390a15a86d2658de9f6`。

这些检查不接触CAN总线或无线设备。R11自动关闭启停已有用户正常反馈，R12新字号尚待实屏验收，不能把离线通过写成实车通过。
