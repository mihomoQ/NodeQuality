#!/usr/bin/env python3
"""Deterministically patch upstream NodeQuality.sh to remove all sponsor ads."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HELPER_START = "# >>> NQ_NO_ADS_HELPER_START"
HELPER_END = "# <<< NQ_NO_ADS_HELPER_END"
NQ_HEADER_VERSION = "v2026-12-24"
NQ_SHORT_CMD = "bash <(curl -sL https://ba.sh/NodeQuality)"


def default_hardwarequality_url(repo: str) -> str:
    owner = repo.split("/", 1)[0]
    return f"https://raw.githubusercontent.com/{owner}/HardwareQuality/main/hardware.sh"


def default_ipquality_url(repo: str) -> str:
    owner = repo.split("/", 1)[0]
    return f"https://raw.githubusercontent.com/{owner}/IPQuality/main/ip.sh"


def default_netquality_url(repo: str) -> str:
    owner = repo.split("/", 1)[0]
    return f"https://raw.githubusercontent.com/{owner}/NetQuality/main/net.sh"


def build_header_script(repo: str, version: str = NQ_HEADER_VERSION) -> str:
    cmd_pad = " " * max(0, (72 - len(NQ_SHORT_CMD)) // 2)
    git_url = f"https://github.com/{repo}"
    git_pad = " " * max(0, (72 - len(git_url)) // 2)
    # "报告时间：2026-12-11 11:55:00 CST  脚本版本：" is 45 display cols + len(version)
    ver_line_w = 45 + len(version)
    ver_pad = " " * max(0, (72 - ver_line_w) // 2)
    return (
        "#!/bin/bash\n"
        "\n"
        "HEADING_DATE=\"$(TZ='Asia/Shanghai' date +'%Y-%m-%d %H:%M:%S CST')\"\n"
        "echo -ne \"\\e[0;36m\"\n"
        "cat <<-EOF\n"
        "########################################################################\n"
        f"{cmd_pad}{NQ_SHORT_CMD}\n"
        f"{git_pad}{git_url}\n"
        f"{ver_pad}报告时间：$HEADING_DATE  脚本版本：{version}\n"
        "########################################################################\n"
        "EOF\n"
        "echo -ne \"\\033[0m\"\n"
    )


def _bash_single_quote(text: str) -> str:
    return "'" + text.replace("'", r"'\''") + "'"


SED_EXPR_1 = (
    r"s/^[[:space:]]*(function[[:space:]]+)?show_ad[[:space:]]*(\(\))?[[:space:]]*[{]/"
    r"show_ad(){ ADLines=0; return 0; }; _nq_disabled_show_ad(){/"
)
SED_EXPR_2 = r"s/^[[:space:]]*show_ad[[:space:]]*;?[[:space:]]*$/ADLines=0/"
SED_EXPR_3 = (
    r'''s#curl([[:space:]]+[^[:space:]|;&)"']+)*[[:space:]]+'''
    r'''("[^"]*ref/(ad[^"]*|sponsor)\.ans"|'''
    r''''[^']*ref/(ad[^']*|sponsor)\.ans'|'''
    r'''[^[:space:]"'|;&)]*ref/(ad[^[:space:]"'|;&)]*|sponsor)\.ans)#false#g'''
)


def build_helper_block() -> str:
    return "\n".join(
        [
            HELPER_START,
            "function _nq_strip_ads(){",
            "    sed -E \\",
            f"        -e {_bash_single_quote(SED_EXPR_1)} \\",
            f"        -e {_bash_single_quote(SED_EXPR_2)} \\",
            f"        -e {_bash_single_quote(SED_EXPR_3)}",
            "}",
            "",
            "function _nq_curl_no_ad(){",
            '    curl "$@" | _nq_strip_ads',
            "}",
            HELPER_END,
        ]
    )


TARGET_URL_RE = re.compile(
    r"https?://[^\s\"'|)>]*(?:check\.place|raw\.githubusercontent\.com/(?:xykt|[^/]+/(?:HardwareQuality|IPQuality|NetQuality))/)",
    re.IGNORECASE,
)

HW_CHECK_PLACE_URL_RE = re.compile(
    r"https?://(?:hardware\.check\.place\b|raw\.githubusercontent\.com/xykt/HardwareQuality/[^\s\"'|)>]+)",
    re.IGNORECASE,
)

IP_CHECK_PLACE_URL_RE = re.compile(
    r"https?://(?:ip\.check\.place\b|raw\.githubusercontent\.com/xykt/IPQuality/[^\s\"'|)>]+)",
    re.IGNORECASE,
)

NET_CHECK_PLACE_URL_RE = re.compile(
    r"https?://(?:net\.check\.place\b|raw\.githubusercontent\.com/xykt/NetQuality/[^\s\"'|)>]+)",
    re.IGNORECASE,
)

CURL_TARGET_RE = re.compile(
    r"(?<![\w-])curl(?=\s+[^|;&)\n]*https?://[^\s\"'|)>]*(?:check\.place|raw\.githubusercontent\.com/(?:xykt|[^/]+/(?:HardwareQuality|IPQuality|NetQuality))/))",
    re.IGNORECASE,
)

QUOTED_CHROOT_TARGET_RE = re.compile(
    r"""^\s*chroot_run\s+["'].*https?://[^\s"'|)>]*(?:check\.place|raw\.githubusercontent\.com/(?:xykt|[^/]+/(?:HardwareQuality|IPQuality|NetQuality))/)""",
    re.IGNORECASE,
)

RAW_PREFIX_RE = re.compile(
    r"""^(raw_file_prefix=["']https://raw\.githubusercontent\.com/)[^/]+/[^/]+(/.*["'])$"""
)

DIRECT_SHOW_AD_DEF_RE = re.compile(
    r"^([ \t]*(?:function[ \t]+)?show_ad[ \t]*(?:\(\))?[ \t]*\{)"
)
DIRECT_SHOW_AD_CALL_RE = re.compile(r"^[ \t]*show_ad[ \t]*;?[ \t]*$")


def strip_existing_helper(text: str) -> str:
    pattern = re.compile(
        rf"\n\n{re.escape(HELPER_START)}\n.*?{re.escape(HELPER_END)}",
        re.DOTALL,
    )
    stripped, count = pattern.subn("", text)
    if count:
        return stripped
    fallback = re.compile(
        rf"\n?{re.escape(HELPER_START)}\n.*?{re.escape(HELPER_END)}\n?",
        re.DOTALL,
    )
    return fallback.sub("\n", text)


def patch_content(
    source: str,
    repo: str,
    ipquality_url: str | None = None,
    hardwarequality_url: str | None = None,
    netquality_url: str | None = None,
) -> str:
    # Normalize CRLF/CR to LF
    text = source.replace("\r\n", "\n").replace("\r", "\n")
    text = strip_existing_helper(text)
    text = re.sub(
        r"^# =+\n# Project:   NodeQuality.*?\n# =+\n",
        "",
        text,
        count=1,
        flags=re.MULTILINE | re.DOTALL,
    )
    agpl_notice = (
        "# ==============================================================================\n"
        f"# Project:   NodeQuality (https://github.com/{repo})\n"
        "# Upstream:  https://github.com/LloydAsp/NodeQuality (AGPL-3.0)\n"
        "# Modified:  2026-12-24 by mihomoQ (ad-free, standalone AGPL-3.0 HQ/IQ/NQ)\n"
        "# License:   GNU Affero General Public License v3.0 (AGPL-3.0) - see LICENSE\n"
        "# ==============================================================================\n"
    )
    if text.startswith("#!/bin/bash\n"):
        text = "#!/bin/bash\n" + agpl_notice + text[len("#!/bin/bash\n"):]
    hq_url = hardwarequality_url or default_hardwarequality_url(repo)
    ipq_url = ipquality_url or default_ipquality_url(repo)
    nq_url = netquality_url or default_netquality_url(repo)

    # 0. Update start_ascii() GitHub repo link and short-link Command line
    text = re.sub(
        r"^(?:Command:\s*|命令：)bash <\(curl -sL https?://[^\n]+\)\n",
        "",
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(
        r"^(Github:\s*)github\.com/[^/\s]+/[^/\s]+$",
        rf"\1github.com/{repo}\nCommand: {NQ_SHORT_CMD}",
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(
        r"^(仓库：)github\.com/[^/\s]+/[^/\s]+$",
        rf"\1github.com/{repo}\n命令：{NQ_SHORT_CMD}",
        text,
        flags=re.MULTILINE,
    )

    lines = text.split("\n")
    helper_block = build_helper_block()

    out_lines: list[str] = []
    helper_inserted = False
    raw_prefix_updated = False
    checkplace_calls = 0
    hq_redirected = 0
    ipquality_redirected = 0
    nq_redirected = 0

    for idx, line in enumerate(lines):
        stripped = line.lstrip()

        # 1. Update raw_file_prefix to point to the fork repository
        m_prefix = RAW_PREFIX_RE.match(line)
        if m_prefix:
            line = f"{m_prefix.group(1)}{repo}{m_prefix.group(2)}"
            raw_prefix_updated = True
            out_lines.append(line)
            if not helper_inserted:
                out_lines.append("")
                out_lines.extend(helper_block.split("\n"))
                helper_inserted = True
            continue

        # 2. Skip comment lines
        if stripped.startswith("#"):
            out_lines.append(line)
            continue

        # 3. Guard against quoted chroot_run strings invoking Check.Place inside chroot
        if QUOTED_CHROOT_TARGET_RE.match(line):
            raise RuntimeError(
                f"Line {idx + 1} invokes Check.Place inside a quoted chroot_run string; "
                f"update scripts/patch_nodequality.py to handle this layout:\n{line}"
            )

        # 3b. Redirect Hardware/IP/Net.Check.Place (and legacy xykt raw URLs) to standalone AGPL-3.0 repos
        if HW_CHECK_PLACE_URL_RE.search(line):
            line, redir_count = HW_CHECK_PLACE_URL_RE.subn(hq_url, line)
            hq_redirected += redir_count
        elif hq_url in line:
            hq_redirected += 1

        if IP_CHECK_PLACE_URL_RE.search(line):
            line, redir_count = IP_CHECK_PLACE_URL_RE.subn(ipq_url, line)
            ipquality_redirected += redir_count
        elif ipq_url in line:
            ipquality_redirected += 1

        if NET_CHECK_PLACE_URL_RE.search(line):
            line, redir_count = NET_CHECK_PLACE_URL_RE.subn(nq_url, line)
            nq_redirected += redir_count
        elif nq_url in line:
            nq_redirected += 1

        # 4. Rewrite curl calls fetching Check.Place / IPQuality scripts to _nq_curl_no_ad
        if TARGET_URL_RE.search(line):
            if "_nq_curl_no_ad" in line:
                checkplace_calls += 1
            else:
                new_line, count = CURL_TARGET_RE.subn("_nq_curl_no_ad", line)
                if count == 0:
                    raise RuntimeError(
                        f"Line {idx + 1} references Check.Place/IPQuality URL without a patchable curl call:\n{line}"
                    )
                line = new_line
                checkplace_calls += count

        # 5. Neutralize any direct show_ad definition or call if upstream ever adds one
        if DIRECT_SHOW_AD_DEF_RE.match(line):
            line = DIRECT_SHOW_AD_DEF_RE.sub(
                "show_ad(){ ADLines=0; return 0; }; _nq_disabled_show_ad(){",
                line,
                count=1,
            )
        elif DIRECT_SHOW_AD_CALL_RE.match(line):
            line = "ADLines=0"

        out_lines.append(line)

    if not helper_inserted:
        # Fallback: insert right after shebang if raw_file_prefix was removed upstream
        insert_at = 1 if out_lines and out_lines[0].startswith("#!") else 0
        out_lines[insert_at:insert_at] = [""] + helper_block.split("\n") + [""]

    if checkplace_calls < 4:
        raise RuntimeError(
            f"Expected >=4 Check.Place/AGPL script invocations in NodeQuality.sh, found {checkplace_calls}."
        )
    if hq_redirected < 1:
        raise RuntimeError("Expected Hardware.Check.Place to be pinned to AGPL-3.0 commit, found 0 matches.")
    if ipquality_redirected < 1:
        raise RuntimeError(
            "Expected IP.Check.Place to be redirected to the forked IPQuality URL, found 0 matches."
        )
    if nq_redirected < 2:
        raise RuntimeError(f"Expected >=2 Net.Check.Place calls pinned to AGPL-3.0 commit, found {nq_redirected}.")

    result = "\n".join(out_lines)
    if not result.endswith("\n"):
        result += "\n"

    # Final sanity check: ensure no unpatched non-comment Check.Place curl calls remain
    in_helper = False
    for lineno, line in enumerate(result.splitlines(), start=1):
        if line == HELPER_START:
            in_helper = True
            continue
        if line == HELPER_END:
            in_helper = False
            continue
        if in_helper or line.lstrip().startswith("#"):
            continue
        if TARGET_URL_RE.search(line) and CURL_TARGET_RE.search(line):
            raise RuntimeError(f"Unpatched Check.Place curl remains at line {lineno}: {line}")

    if not raw_prefix_updated:
        print(
            "Warning: raw_file_prefix line not found; helper was inserted after shebang.",
            file=sys.stderr,
        )

    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Patch upstream NodeQuality.sh to strip all sponsor ads."
    )
    parser.add_argument(
        "script",
        type=Path,
        default=Path("NodeQuality.sh"),
        nargs="?",
        help="Path to NodeQuality.sh (default: NodeQuality.sh)",
    )
    parser.add_argument(
        "--repo",
        default="mihomoQ/NodeQuality",
        help="Fork owner/repo for raw_file_prefix (default: mihomoQ/NodeQuality)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check whether the script is already patched without modifying it.",
    )
    parser.add_argument(
        "--header",
        type=Path,
        default=None,
        help="Optional path to part/header.sh (defaults to sibling part/header.sh if it exists).",
    )
    args = parser.parse_args()

    original = args.script.read_bytes().decode("utf-8")
    patched = patch_content(original, args.repo)

    header_path = args.header
    if header_path is None:
        candidate = args.script.parent / "part" / "header.sh"
        if candidate.is_file():
            header_path = candidate

    expected_header = build_header_script(args.repo) if header_path is not None else None

    if args.check:
        if original != patched:
            print(f"{args.script} is not up-to-date with the ad-removal patch.", file=sys.stderr)
            return 1
        if header_path is not None and expected_header is not None:
            cur_hdr = header_path.read_bytes().decode("utf-8")
            if cur_hdr != expected_header:
                print(f"{header_path} is not up-to-date with the header patch.", file=sys.stderr)
                return 1
        print(f"{args.script} matches the expected patch.")
        return 0

    args.script.write_bytes(patched.encode("utf-8"))
    if header_path is not None and expected_header is not None:
        header_path.write_bytes(expected_header.encode("utf-8"))
        print(f"Patched {args.script} and {header_path} successfully (repo={args.repo}).")
    else:
        print(f"Patched {args.script} successfully (repo={args.repo}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
