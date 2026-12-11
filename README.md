# NodeQuality

基于 [LloydAsp/NodeQuality](https://github.com/LloydAsp/NodeQuality) 自用修改的去广告版 NQ，在临时 chroot 沙箱（BenchOS）里跑完硬件、IP、网络和回程测试后自动清理，通过 GitHub Actions 每 6 小时自动同步上游更新。

## 使用方法

```bash
bash <(curl -sL https://ba.sh/nodequality)
```

备用地址（GitHub Raw）：

```bash
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/NodeQuality/main/NodeQuality.sh)
```

支持原版所有命令行参数，直接加在后面即可，例如：

```bash
bash <(curl -sL https://ba.sh/nodequality) -4
bash <(curl -sL https://ba.sh/nodequality) -6
bash <(curl -sL https://ba.sh/nodequality) -E
```

## 和原版的区别

- 去掉了运行过程中拉取的 HardwareQuality / NetQuality / IPQuality 赞助广告
- IP 质量检测默认改用自维护的 [mihomoQ/IPQuality](https://github.com/mihomoQ/IPQuality)（含 IGAudio / Meta / Spotify 检测、多项解锁修复及 5×2 双栏排版）
- 精简了启动页里的频道与外链信息

## 致谢

- 原项目：[LloydAsp/NodeQuality](https://github.com/LloydAsp/NodeQuality)
- 测试脚本：[xykt](https://github.com/xykt)（HardwareQuality / IPQuality / NetQuality）
