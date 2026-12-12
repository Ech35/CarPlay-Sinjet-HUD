# U6A 8952 R3 源码

对应 R3 的导航转换核心、BLE 后台、诊断 CGI 与管理页。新增顶部文字模式、底部 V2 三栏和路线进度，保留 R2c 的底层订阅、认证与开机连接路径。

输入是**已公开的原字节 R2c IMG**，不是原厂底包或重新链接出的 R2c。`pack.py` 检查固定 SHA-256，只替换三个文件，其余文件、元数据、项目描述和内核原样保留。

1. 安装根目录 `requirements.txt`，准备 Zig 0.13.0、sqfstar。
2. 将 [R2c IMG](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.3.0/8952_26052617.8952.1_HUD_R2c.img) 保存为 `inputs/8952_26052617.8952.1_HUD_R2c.img`。
3. 在仓库根目录执行：

```powershell
python src/u6a-8952-r3/build.py --zig C:/tools/zig/zig.exe --sqfstar C:/tools/squashfs/sqfstar.exe --test
```

也可用环境变量 `ZIG` 和 `SQFSTAR`。Windows 上已核对输出与交付 R3 相同；不同工具版本可能改变字节，不能跳过输入断言。

输出 `dist/u6a-r3/8952_26052617.8952.1_HUD_R3.img`。预期 SHA-256：`1abe3b5de610c634578e563492003e2bf29287ab251f690cbb1ada2e4ba1706f`。

`--test` 运行合成导航边界、六种顶部文字和底部三栏测试，不读取私有日志，不连接实际 HUD。完整协议回放摘要见 [验证范围](../../docs/validation.md)。新增功能尚待实机验收。

`core/` 为状态和格式化核心，`relay.h` 为后台接入，`display.h` 为持久设置，`u6hud_ble.c` 为蓝牙与网页接口，`prepare_ui.py` 从本地模板生成管理页，`pack.py` 封包。
