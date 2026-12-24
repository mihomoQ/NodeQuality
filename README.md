# NodeQuality

无广告的 VPS 综合体检脚本，在临时 chroot 沙箱（BenchOS）中运行硬件、IP、网络与三网回程测试，完成后自动清理环境，不污染宿主机。

## 快速开始

```bash
bash <(curl -sL https://ba.sh/NodeQuality)
```

备用地址（GitHub Raw）：

```bash
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/NodeQuality/main/NodeQuality.sh)
```

## 检测项

全部子脚本均已切换为纯 **AGPLv3** 独立维护的无广告版本，并在调用层保留去广告过滤：

| 模块 | 来源仓库 | 说明 |
| :--- | :--- | :--- |
| **硬件质量** | [mihomoQ/HardwareQuality](https://github.com/mihomoQ/HardwareQuality) | 虚拟化、OS、CPU、GPU、内存、硬盘与性能跑分（交互可选默认 `y` / 快速 `f` / 深度 `v`） |
| **IP 质量与解锁** | [mihomoQ/IPQuality](https://github.com/mihomoQ/IPQuality) | MaxMind、5 大 RIR RDAP 网段归属与租赁、ProxyCheck、10 项流媒体/社交/AI 解锁、11 家邮局与 51 IPv4 + 7 IPv6 活跃 DNSBL |
| **网络质量** | [mihomoQ/NetQuality](https://github.com/mihomoQ/NetQuality) | BGP、NAT、接入连通性、大陆三网延迟与路由、国内 Speedtest 与国际 iPerf3（交互可选低流量 `l`） |
| **三网回程路由** | [mihomoQ/NetQuality](https://github.com/mihomoQ/NetQuality) | 基于 `-R -n -S 123` 输出三网完整回程路由追踪 |

## 常用参数

参数直接追加在命令后，例如 `bash <(curl -sL https://ba.sh/NodeQuality) -4 -E`：

| 参数 | 说明 |
| :--- | :--- |
| `-4` / `-6` | 仅测试 IPv4 / IPv6 |
| `-E` / `-e` | 输出英文界面与报告 |
| `-d <dir>` / `-D <dir>` | 指定 BenchOS 临时工作目录 |

## 致谢与协议

- 本项目基于 [LloydAsp/NodeQuality](https://github.com/LloydAsp/NodeQuality)（AGPLv3）修改维护，继续遵循 [GNU AGPLv3](LICENSE) 开源。
- 配套测试脚本基于 [xykt](https://github.com/xykt) 2026-12-12 协议变更前的纯 **AGPLv3** 历史版本独立维护：[HardwareQuality](https://github.com/mihomoQ/HardwareQuality)（`229e193`）· [IPQuality](https://github.com/mihomoQ/IPQuality)（`7eb9bd0`）· [NetQuality](https://github.com/mihomoQ/NetQuality)（`709e767`）。
