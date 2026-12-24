# NodeQuality

基于 [LloydAsp/NodeQuality](https://github.com/LloydAsp/NodeQuality)（AGPLv3）修改的去广告版 NQ，在临时 chroot 沙箱（BenchOS）中运行硬件、IP、网络及回程测试，完成后自动清理环境，继续遵循 **GNU AGPLv3** 协议开源。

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
- 三个子脚本均切换为基于纯 **AGPLv3** 历史版本独立维护的自有仓库，彻底脱钩上游 2026-12-12 变更协议后的版本：
  - [mihomoQ/HardwareQuality](https://github.com/mihomoQ/HardwareQuality)（基于 `229e193`）
  - [mihomoQ/NetQuality](https://github.com/mihomoQ/NetQuality)（基于 `709e767`）
  - [mihomoQ/IPQuality](https://github.com/mihomoQ/IPQuality)（基于 `7eb9bd0`，含 RDAP 网段归属与租赁识别、ProxyCheck、IGAudio / Meta / Spotify 检测、11 家现代邮局与 51 个 IPv4 + 7 个原生 IPv6 活跃 DNSBL）
- 精简启动页中的频道与外链信息

## 致谢

- 上游项目：[LloydAsp/NodeQuality](https://github.com/LloydAsp/NodeQuality)
- 测试脚本：[xykt](https://github.com/xykt)（HardwareQuality / IPQuality / NetQuality 的 AGPLv3 历史版本）
