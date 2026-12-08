# 信界 HUD 刷写器 · Android 0.3.0

[下载 APK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SinjetHUD-Flasher-0.3.0.apk) · [手机刷写教程](../docs/hud-flasher.md) · [源码包](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SinjetHUD-Flasher-0.3.0-source.zip) · [校验清单](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-flasher-v0.3.0/SHA256SUMS.txt)

本次公开现有已签名安装包，保持原字节，不重新编译或重签。包名 `cn.sinjet.hudflasher`，versionCode 3，Android 6.0+。

- 本地 PAK、远程 JSON 清单或直链、校验后缓存、固件副本与离线日志导出。
- 自动传输取代手动三档，按设备能力选择写入方式；重复请求自动回退，GATT 串行提交。
- 实际/平均速度、用时与预计剩余；刷写时自动常亮。
- 保留型号、版本、记录头、内容 MD5、边界和传输区间摘要检查。历史块表仅作诊断。
- 等待 HUD 文件就绪后人工确认安装，重连核对同一设备的型号与版本，不把断链当成功。

APK v1/v2/v3 签名、版本和权限已核对；协议、样本、权限、HTTP 和 GATT 边界测试有既有验证记录。后续已有项目作者使用 0.3.0 在 SA0 上刷写成功的反馈，不代表所有手机/HUD 均已实测。

APK：930,607 字节，SHA-256：`0757a704f709487d754ad99665a24663e3f69bd282b30a10fc19622dc913c022`。

另附中文使用说明、清单示例和源码 ZIP；源码包不包含签名私钥、测试固件或原始日志。原有盒子及 HUD 固件 Release 保持独立。

iOS 用户可参考 [bylinxx/SinjetHUDTool](https://github.com/bylinxx/SinjetHUDTool)。部分构建有块校验兼容性反馈，具体 1.0 源码与公开样本核对见[教程](../docs/hud-flasher.md#ios-车友工具与块校验不通过)。
