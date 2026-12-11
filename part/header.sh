#!/bin/bash

HEADING_DATE="$(TZ='Asia/Shanghai' date +'%Y-%m-%d %H:%M:%S CST')"
echo -ne "\e[0;36m"
cat <<-EOF
########################################################################
               bash <(curl -sL https://ba.sh/NodeQuality)
                 https://github.com/mihomoQ/NodeQuality
        报告时间：$HEADING_DATE  脚本版本：v2026-12-11
########################################################################
EOF
echo -ne "\033[0m"
