# NodeQuality（去广告版）

基于 [LloydAsp/NodeQuality](https://github.com/LloydAsp/NodeQuality) 的**去广告优化版 NQ（NodeQuality）**——在临时 chroot 沙箱（BenchOS）中无痕运行 VPS 综合测试（硬件、IP 质量、网络质量、回程路由），测完自动清理环境。

## 测试命令

```bash
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/NodeQuality/main/NodeQuality.sh)
```

常用参数：

```bash
# 仅测 IPv4
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/NodeQuality/main/NodeQuality.sh) -4

# 仅测 IPv6
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/NodeQuality/main/NodeQuality.sh) -6

# 英文输出
bash <(curl -sL https://raw.githubusercontent.com/mihomoQ/NodeQuality/main/NodeQuality.sh) -E
```

## 相对上游的主要改动

- **移除所有赞助广告**：运行时流式过滤 `Hardware.Check.Place` 与 `Net.Check.Place` 的 `show_ad()` 及广告资源请求，无赞助横幅刷屏。
- **集成优化版 IPQuality**：IP 质量检测自动调用 [mihomoQ/IPQuality](https://github.com/mihomoQ/IPQuality)（去广告、修复 Reddit/Netflix/AmazonPV/TikTok、新增 IGAudio / Meta / Spotify 与 5×2 紧凑双栏排版）。
- **精简报告抬头**：清理原频道/外链信息，统一日期版本号。
- **自动同步上游提交**：通过 GitHub Actions 每 6 小时自动同步 `LloydAsp/NodeQuality` 新提交，遇冲突时自动重打补丁并通过校验。

## 致谢

- 上游项目：[LloydAsp/NodeQuality](https://github.com/LloydAsp/NodeQuality)
- 核心子脚本：[xykt](https://github.com/xykt)（HardwareQuality / IPQuality / NetQuality）
