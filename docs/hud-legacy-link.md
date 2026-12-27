# 悦联联动恢复候选 · SA0 231018 R12a 与 CA0 261129 R1a

**中后期改款车型请自行测试。两款固件均为候选版，已通过离线验证，待实车验证。**

本次参照 CA0 220510 恢复悦联自动识别逻辑，针对车机高度、亮度调节及原车 CarLife 转向提示联动。保留各自原有的图标、布局、蓝牙导航映射和菜单。盒子无需随本次更新。

| HUD 模块 | 候选固件 | 内部版本 | 基于 |
| --- | --- | --- | --- |
| HUDBASA0 | [231018 R12a PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-legacy-link-rc1/mcu_HUDBASA0_231018_R12a.pak) | 20231018 | [SA0 231010 R12](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.4.0) |
| HUDBACA0 | [261129 R1a PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-legacy-link-rc1/mcu_HUDBACA0_261129_R1a.pak) | 20261129 | [CA0 261127 R1](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.5.0-rc1) |

**按完整模块号选一个文件，两款不能混刷。** 版本号高于此前的恢复包，刷写器可能拒绝直接降级。请在停车且供电稳定时操作。升级后先检查启动和高度，再分别测试车机设置、原车 CarLife 转向与蓝牙导航。

[构建源码](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-legacy-link-rc1/HUD_Legacy_Link_Source.zip) · [校验清单](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-legacy-link-rc1/SHA256SUMS.txt) · [离线验证记录](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-legacy-link-rc1/VALIDATION.json)

## 联动方式

供电条件满足后，HUD 根据原车导航和设置两类报文分别记录识别标记。两项条件齐备后，按已有逻辑处理高度、亮度、导航刷新及相关周期通信。车机能否显示设置入口及允许调节仍取决于实际通信条件。

若设置先到，可能要等下一次设置更新才会应用目标高度。启动时请留意成像板有无意外移动。原车导航有有效动作时，普通蓝牙转向会让位，原车导航结束后可重新接收蓝牙转向。

## 验证范围

两款均完成 713 组联动逻辑对照、原有图片资源逐项比对、包内记录校验及安卓刷写器整包模拟传输。SA0 沿用未修改资源中的历史块表诊断差异。详细数据见验证记录。未执行车辆总线、实机投影或真实蓝牙刷写测试。

[版本选择](versions.md) · [源码构建](../src/hud-legacy-link/README.md)
