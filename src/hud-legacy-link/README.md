# 悦联联动恢复候选构建

使用 Python 3.10 以上版本与 keystone-engine 0.9.2，在仓库根目录执行。脚本依赖仓库自带的 tools/hud_pak_tool.py。下载独立源码 ZIP 时，保持解压后的目录结构即可。

1. 按模块选择 [SA0 R12](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.4.0/mcu_HUDBASA0_231010_R12.pak) 或 [CA0 R1](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/mcu_HUDBACA0_261127_R1.pak)，将对应输入包放在根目录。
2. 安装依赖，并按需要选择下面的一条构建命令。程序会核对输入文件的 SHA-256，只接受上述两个基线。

```shell
python -m pip install keystone-engine==0.9.2
python src/hud-legacy-link/build.py mcu_HUDBASA0_231010_R12.pak
python src/hud-legacy-link/build.py mcu_HUDBACA0_261127_R1.pak
```

输出位于 dist 目录。请对照 [校验清单](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/hud-legacy-link-rc1/SHA256SUMS.txt)。无需先将输入包刷入 HUD。脚本在本地离线运行，保留各自原版资源及所有原有开关。原有资源及第三方代码沿用各自许可。

- SA0 R12a SHA-256　`76442118677c0758dbfe5b4a0e485e2494c1a05e11d73961bbbca5ff1e266ddf`
- CA0 R1a SHA-256　`f261b7d3d4a3700736fa25c40ad0307772837feeb28cc4d95f3a5da028007242`
