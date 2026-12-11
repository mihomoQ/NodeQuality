# NodeQuality

基于 [LloydAsp/NodeQuality](https://github.com/LloydAsp/NodeQuality) 修改的去广告版 NQ，在临时 chroot 沙箱（BenchOS）中运行硬件、IP、网络及回程测试，完成后自动清理环境，并通过 GitHub Actions 每 6 小时自动同步上游更新。

## 使用方法

```bash
bash <(curl -sL https://ba.sh/NodeQuality)
```

备用地址（GitHub Raw）：

```bash
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/NodeQuality/main/NodeQuality.sh)
```

兼容原版所有命令行参数，直接附加在命令后即可，例如：

```bash
bash <(curl -sL https://ba.sh/NodeQuality) -4
bash <(curl -sL https://ba.sh/NodeQuality) -6
bash <(curl -sL https://ba.sh/NodeQuality) -E
```

## 主要改动

- 移除运行过程中拉取的 HardwareQuality / NetQuality / IPQuality 赞助广告
- IP 质量检测默认切换为 [mihomoQ/IPQuality](https://github.com/mihomoQ/IPQuality)（含 IGAudio / Meta / Spotify 检测、多项解锁修复与 5×2 双栏布局）
- 精简启动页中的频道与外链信息

## 致谢

- 上游项目：[LloydAsp/NodeQuality](https://github.com/LloydAsp/NodeQuality)
- 测试脚本：[xykt](https://github.com/xykt)（HardwareQuality / IPQuality / NetQuality）
