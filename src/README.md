# 源码索引

[当前成品](../docs/versions.md)包括U5 R24a、SA0 R12等。本次补齐[SA0 R12可重建源码](hud-sa0-r12/README.md)：从公开R7重建R11/R12并核对原字节哈希。U5 R24a的完整镜像重建入口仍未补齐，旧源码快照不能冒充新版本；范围以[构建说明](../docs/build.md)为准。

为保留已验证的相对 include，源码快照保留原有目录名，而不是机械移动到新的 core/platforms。

- **[`hud-baca0-r1/`](hud-baca0-r1/README.md)**：261127候选，复用CA0原生基础并增加V2三栏；从bylinxx原261126重建，待实机。
- **[`hud-bafb0-r3/`](hud-bafb0-r3/README.md)**：201018显示修复候选，完整动态回放、源码ZIP和Git目录重建一致；待实机。
- **[`hud-bafb0-r2a/`](hud-bafb0-r2a/README.md)**：201016修复版，2026-12-16 本次用户实机测试通过，补齐小车样式、初始隐藏新增控件，增加原厂整页绘制回归；输入公开R1，输出哈希与成品一致。
- `hud-bafb0-r2/`：已知启动故障的历史R2，暂停刷入；仅保留用于对照。
- **`u6a-8952-r3/`**：R3独立核心、BLE/显示配置、管理页和三文件封包；输入原字节公开R2c。
- **`hud-sa0-r12/`**：SA0 R11启停C/汇编、R12巡航私有样式、初始化数据编码、构包和原始指令验证；输入公开R7。
- `ble-r18/core/`：GPL-3.0-or-later 的导航状态、车道排序、兼容/完整图标转换。
- `ble-r18/`：U5 BLE 服务和公共适配层；`test_adapter.py` 只包含合成数据。
- `iap_patch/`、`u5hud-runtime-r18/`、`u5hud-web-r18/`：U5 原厂库叠加、诊断与管理页。
- `u6a-8952-r2c/`：历史R2c构建入口；修复晚挂载配置恢复，保留 R2a 的进程身份校验。
- `hud-bafb0-r1/`：FB0 专用补丁、构包和原厂 Thumb 路径仿真验证。
- `hud-icons-r3/icon_ids.h`：扩展蓝牙编号 40–85，区别于 HUD 内部逻辑资源编号。

原厂可执行程序、历史固件、私有测试抓包不在此目录。构建时由用户提供对应指纹的输入。

适配新盒子时从[跨品牌教程](../docs/box-porting.md)及[设备记录模板](../examples/box-porting/device-profile.md)开始。路先行 CPBox 镜像可以使用[只读检查脚本](../tools/inspect_cpbox.py)识别项目号。
