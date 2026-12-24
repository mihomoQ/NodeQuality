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
- `HardwareQuality`（commit `229e193`）与 `NetQuality`（commit `709e767`）均锁定至上游 2026-12-12 更改协议前的最后一个 **AGPLv3** 版本，不拉取后续变更协议的版本
- IP 质量检测默认切换为基于 AGPLv3 维护的 [mihomoQ/IPQuality](https://github.com/mihomoQ/IPQuality)（含 RDAP 网段归属与租赁识别、ProxyCheck、IGAudio / Meta / Spotify 检测、11 家现代邮局与 40 个活跃 DNSBL）
- 精简启动页中的频道与外链信息

## 致谢

- 上游项目：[LloydAsp/NodeQuality](https://github.com/LloydAsp/NodeQuality)
- 测试脚本：[xykt](https://github.com/xykt)（HardwareQuality / IPQuality / NetQuality 的 AGPLv3 历史版本）
