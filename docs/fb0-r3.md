# FB0 201018 R3 显示修复候选

**仅 HUDBAFB0，离线通过、尚待实机回测。** [主PAK](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/mcu_HUDBAFB0_201018_R3.pak) · [源码ZIP](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/FB0_201018_R3_Source.zip) · [仓库源码](../src/hud-bafb0-r3/README.md) · [校验清单](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/SHA256SUMS.txt)

## 修复对应关系

| 问题 | 本次处理 |
| :--- | :--- |
| 小车固定、条体矩形 | 使用SA0原圆头遮罩与位移规则做FB0适配；同次提交比例与小车，清除完整移动通道 |
| 挡位和巡航空间不足 | 挡位字母/数字整体左移16px，巡航实际字体20px、32px框；底部三栏原位 |
| 有效零车速漏画 | 发布扩展页时复制原页面实时状态，进入/返回导航页使绘制缓存失效；不改CAN车速 |
| 漏更新、重复初始化 | 同路线初始化保留已收进度，遗漏提交约250ms后重试，每秒补刷最新状态 |
| 低速图标视觉偏移 | 速度位数/单位变化后补画同一动作，主图标坐标和映射不改；实际故障仍需回测 |

不是SA0二进制整套原样移植：FB0内部绘制与刷新由本型号适配。**旧版约五分之一处卡住未在同步距离回放中复现；本候选加强提交和重画，但不能提前说已找到实车唯一原因或已根治。** 收不到新的距离时也不会凭空推算进度。

原CAN、发动机、折叠和启动RAM保持；本次未新增时钟或任意消息弹窗。盒子继续用U6A R3。四张主题表是代码表数量，不代表四套实物主题都已验收。

## 操作与回测

按[刷写教程](hud-flasher.md)核对完整模块号后导入主PAK，完成“传输→文件就绪→确认安装→重连核对201018”，退出刷写器再让盒子连接。

停车先看开机数字0、菜单往返、原可用主题、底部三栏和结束清屏；正常使用中再核对全程路线、小车、9/10位数变化、挡位、两/三位巡航及点火/熄火。由乘客观察或停车看记录，不必故意走错路口。

需要回R1功能时用[201019备用恢复包](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/download/v0.5.0-rc1/mcu_HUDBAFB0_201019_restore_R1.pak)，并关闭盒子底部三栏和路线进度，完整图标保留。**恢复包不是主包之后必刷的一步**，也不是原厂或Bootloader救砖包；日期较高，之后不能直接重装低日期候选。

主包3,227,648字节，SHA-256：`883122c0d84cafb83d651eabe59514279bf8b823000155ba7f307fb121f13bf7`。新路线绘制已执行到模拟帧缓冲写入，旧原厂最终PNG/字体/DMA和实际RTOS/蓝牙、车辆与投影仍有边界。[验证报告](../reports/fb0-r3-public.json) · [完整候选Release](https://github.com/Ech35/CarPlay-Sinjet-HUD/releases/tag/v0.5.0-rc1)
