# 构建与本机验证

当前成品见[版本页](versions.md)。SA0 R12已提供从公开R7输入重建R11/R12的独立入口，并核对成品SHA-256；不依赖作者个人目录。U5 R24a完整镜像源码入口仍未在本次补齐，旧R18脚本不会生成同哈希R24a；其他源码范围按下文说明。

Python 3.11+；安装 `pip install -r requirements.txt`。原厂输入全部放在被 Git 忽略的 inputs/，仓库不自动下载原厂固件。

路先行 **U5 / 2734** 和 **U6A / 8952** 的原厂底包选择与哈希见[盒子下载与刷写](luxianxing-flashing.md)。其他品牌先按[适配教程](box-porting.md)确认平台接口。

## 公共核心

Windows 下准备 Zig 0.13.0，执行：

```powershell
pwsh -File src/ble-r18/test.ps1 -Zig C:/tools/zig/zig.exe -Python python
```

覆盖当前动作与未来动作、文字优先级、距离有效性、推荐车道、图标编号、兼容模式及清屏；不连接无线设备。

## SA0 R12

输入为本项目公开的[SA0 231002 R7 PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.2.0/mcu_HUDBASA0_231002_R7.pak)，不是原厂221019，也不是同日期恢复包。保存为`inputs/sa0-r7.pak`，SHA-256必须为`bb519e85707aa52cdfd3eb5846359b348f06031f406d1e08bcbb037be62649e9`。

安装本页顶部requirements并准备**Zig 0.13.0**。在仓库根目录执行：

```powershell
python -B src/hud-sa0-r12/build.py --zig C:/tools/zig/zig.exe --verify
```

Linux/macOS将`--zig`换成自己的Zig路径，或设置环境变量`ZIG`。本次实际重建验证在Windows、干净Python环境完成，其他平台仍应自行运行同一校验。

输出`dist/sa0-r12/mcu_HUDBASA0_231010_R12.pak`，SHA-256应为`d35a9f9c27a7af3118286dab0a78883f1b705aa27c5d0390a15a86d2658de9f6`。先重建的R11也必须与其固定哈希一致，随后才允许追加R12固定地址补丁。

`--verify`执行实际打包Thumb指令的42组启停/菜单/配置场景，核对256个巡航数值、三主题3003个动态路线位置及PAK校验。CAN、时钟、堆和绘图设备边界为模拟，不连接车辆或HUD。所有中间文件和本机报告都写入被忽略的`dist/sa0-r12/`。

[源码与逐文件说明](../src/hud-sa0-r12/README.md) · [源码ZIP](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/SA0_R12_Source.zip) · [版本变化](../releases/hud-basa0-231010-r12.md)

现有工具容器仍用于导航核心与FB0；SA0需要另提供Zig0.13.0，不能认为旧容器镜像已经包含此构建入口和编译器。

## FB0 R2a / U6A R3

当前使用[FB0 R2a修复版构建入口](../src/hud-bafb0-r2a/README.md)和[U6A R3构建入口](../src/u6a-8952-r3/README.md)，分别以公开R1 PAK、原字节R2c IMG为输入。已在公开目录重建并核对与交付包相同的SHA-256；不依赖作者桌面、缓存或私有抓包。

```powershell
python src/hud-bafb0-r2a/build.py --zig C:/tools/zig/zig.exe
python src/hud-bafb0-r2a/verify.py
python src/u6a-8952-r3/build.py --zig C:/tools/zig/zig.exe --sqfstar C:/tools/squashfs/sqfstar.exe --test
```

旧201014 R2有已复现的图片节点越界，暂停刷入；201016 R2a 已于 2026-12-16 收到用户实机测试正常的反馈，范围见[验证说明](validation.md)。补充执行原厂整页绘制回归的方法见[R2a源码说明](../src/hud-bafb0-r2a/README.md)，源码ZIP中已附负向夹具。

R3保留R2c原厂/iAP2补丁字节，只构建新worker、诊断和页面；没有把旧R2c重新链接版冒充交付基线。新增功能仍待实机。

## FB0 专用固件（R1历史入口）

放入 `inputs/mcu_HUDBAFB0_201012.pak`，SHA-256 必须为 `eb6b541a6a6050349f64d1cdb7b52459bf5d810c4e214ccc1b7777f63788f9dc`。执行：

```powershell
python -B src/hud-bafb0-r1/build.py
```

输出 `src/hud-bafb0-r1/candidate.pak` 和验证记录，这些构建产物不会进入 Git。新图来自 assets，复用图从原厂输入读取；无需作者桌面目录、审核表或 BASA0 完整固件作图像供体。

## U6A R2c

放入 `inputs/u6a-stock.img`，底包必须为 8952 / 26052617.8952.1。先运行 `python tools/extract_stock.py u6a` 提取本机输入；使用 Zig 0.13.0，运行 `pwsh -File src/u6a-8952-r2c/build.ps1 -Zig C:/tools/zig/zig.exe -Python python`。公开构建入口使用 Zig 的标准 musl 链接方式，不需要作者本机缓存路径；生成文件可能与原发布版的链接布局不同，应独立验证后使用。

构建脚本输出自己的 ELF 载荷、诊断 CGI 和 HUD 后台；pack.py 只在本机叠加到指纹一致的原厂程序。完整镜像执行 `python tools/assemble_u6a.py`，需另安装 sqfstar，并将完整路径设置到环境变量 SQFSTAR。构包保留项目描述、内核、原始客户分区长度与元数据，并核对 CPIO 和外层 MD5。

构包时会从同一个原厂底包读取管理页，应用 `src/u6a-8952-r2c/management-page.patch.json` 并核对重建页面的 SHA-256。

重新编译后可执行 `python src/u6a-8952-r2c/test_api.py` 和 `python src/u6a-8952-r2c/test_worker_boot.py`，检查 30 项 ARM 接口和七项当前后台启动场景。它们使用合成文件系统与蓝牙尝试，不需要历史版本或真实抓包。

## U5

已收录 R18 核心、BLE、原厂库钩子、诊断与管理页。iap_patch 需要从用户提供的对应原厂镜像提取 customer/app/libiap_new.so，执行其 build.ps1；runtime 与 BLE 各有构建入口。完整镜像集成需按原厂文件树执行 repack_u5.py 并核对本机输出，不宣称只凭本文已经跨工具链复现交付镜像。该部分的公开复现说明仍需完善，初次使用优先选择对应成品。

不同版本的原厂 ELF/PAK 不可通过跳过断言强行构建。构建成功仍需要实机检查。

## CA0 R1 / FB0 R3 候选（v0.5.0-rc1）

[CA0 可重建入口](../src/hud-baca0-r1/README.md)从原bylinxx 261126重建；[FB0 可重建入口](../src/hud-bafb0-r3/README.md)从公开R1重建，并以公开R2a作对照。两个Git目录与两个Source ZIP分别重建和运行回归，主PAK哈希与交付文件完全一致。新版本仍待实机，不改盒子IMG。
