#!/usr/bin/env python3
"""Verify NodeQuality.sh syntax, patch integrity, and runtime ad-stripping behavior."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True

from patch_nodequality import (
    CURL_TARGET_RE,
    HELPER_END,
    HELPER_START,
    HQ_AGPL_URL,
    HW_CHECK_PLACE_URL_RE,
    IP_CHECK_PLACE_URL_RE,
    NET_CHECK_PLACE_URL_RE,
    NQ_AGPL_URL,
    TARGET_URL_RE,
    default_ipquality_url,
    patch_content,
)

LIVE_CHECKPLACE_SCRIPTS = [
    ("HardwareQuality (AGPL-3.0 pinned)", HQ_AGPL_URL),
    ("NetQuality (AGPL-3.0 pinned)", NQ_AGPL_URL),
]


def find_bash() -> str:
    env_bash = os.environ.get("BASH_BIN")
    if env_bash and Path(env_bash).is_file():
        return env_bash
    for candidate in (
        shutil.which("bash"),
        r"D:\Software\Git\bin\bash.exe",
        r"C:\Program Files\Git\bin\bash.exe",
    ):
        if candidate and Path(candidate).is_file():
            # Skip WSL stub if Git bash is preferred on Windows and WSL isn't configured
            if candidate.lower().endswith(r"\system32\bash.exe"):
                continue
            return candidate
    raise RuntimeError("Could not locate a working bash executable.")


def run_bash(bash_bin: str, args: list[str], stdin_data: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [bash_bin, *args],
        input=stdin_data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def extract_helper_code(script_text: str) -> str:
    m = re.search(
        rf"{re.escape(HELPER_START)}\n(.*?)\n{re.escape(HELPER_END)}",
        script_text,
        re.DOTALL,
    )
    if not m:
        raise AssertionError("Helper block not found in NodeQuality.sh")
    return m.group(1)


def verify_static(script_path: Path, repo: str, bash_bin: str) -> str:
    raw_bytes = script_path.read_bytes()
    if b"\r" in raw_bytes:
        raise AssertionError(f"{script_path} contains CR (\\r) characters; must be pure LF.")

    text = raw_bytes.decode("utf-8")
    if not text.startswith("#!/bin/bash\n"):
        raise AssertionError("NodeQuality.sh must start with #!/bin/bash")

    # Idempotency check
    repatched = patch_content(text, repo)
    if repatched != text:
        raise AssertionError("patch_nodequality.py is not idempotent on NodeQuality.sh")

    # Verify bench_os_url still points to upstream releases
    if "github.com/LloydAsp/NodeQuality/releases/" not in text:
        raise AssertionError("bench_os_url should remain pointing to upstream LloydAsp/NodeQuality releases")

    # Verify raw_file_prefix and start_ascii GitHub URLs point to fork
    if f"raw.githubusercontent.com/{repo}/" not in text:
        raise AssertionError(f"raw_file_prefix does not point to {repo}")
    if f"github.com/{repo}" not in text:
        raise AssertionError(f"start_ascii() does not reference github.com/{repo}")
    if "Github: github.com/LloydAsp/NodeQuality" in text or "仓库：github.com/LloydAsp/NodeQuality" in text:
        raise AssertionError("Upstream github.com/LloydAsp/NodeQuality still appears in start_ascii()")
    if "run.NodeQuality.com" in text:
        raise AssertionError("Upstream run.NodeQuality.com command still appears in NodeQuality.sh")
    if "Command: bash <(curl -sL https://ba.sh/NodeQuality)" not in text or "命令：bash <(curl -sL https://ba.sh/NodeQuality)" not in text:
        raise AssertionError("Short link bash <(curl -sL https://ba.sh/NodeQuality) missing from start_ascii()")

    # Verify part/header.sh if present
    header_path = script_path.parent / "part" / "header.sh"
    if header_path.is_file():
        hdr_raw = header_path.read_bytes()
        if b"\r" in hdr_raw:
            raise AssertionError(f"{header_path} contains CR bytes; must be pure LF.")
        hdr_txt = hdr_raw.decode("utf-8")
        if f"https://github.com/{repo}" not in hdr_txt:
            raise AssertionError(f"{header_path} missing fork GitHub URL")
        if "bash <(curl -sL https://ba.sh/NodeQuality)" not in hdr_txt:
            raise AssertionError(f"{header_path} missing short link command")
        for forbidden in ("t.me/nodeselect", "NodeQuality.com", "LloydAsp"):
            if forbidden in hdr_txt:
                raise AssertionError(f"{header_path} still contains forbidden text: {forbidden}")
        hchk = run_bash(bash_bin, ["-n", str(header_path)])
        if hchk.returncode != 0:
            raise AssertionError(f"bash -n failed on {header_path}:\n{hchk.stderr.decode('utf-8', 'replace')}")

    # Verify strict AGPL-3.0 baseline & pinned sub-scripts
    if "GNU Affero General Public License v3.0 (AGPL-3.0)" not in text:
        raise AssertionError("Missing AGPL-3.0 modification notice in NodeQuality.sh")
    if "XYCS-1.0" in text:
        raise AssertionError("Unexpected XYCS-1.0 reference in NodeQuality.sh")
    lic_path = script_path.resolve().parent / "LICENSE"
    if not lic_path.is_file():
        raise AssertionError("NodeQuality LICENSE file is missing!")
    lic_norm = lic_path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(lic_norm).hexdigest() != "8486a10c4393cee1c25392769ddd3b2d6c242d6ec7928e1414efff7dfb2f07ef":
        raise AssertionError("NodeQuality LICENSE does not match verbatim GNU AGPLv3 SHA-256!")

    expected_ipq = default_ipquality_url(repo)
    approved_urls = {HQ_AGPL_URL, expected_ipq, NQ_AGPL_URL}
    for req_url in approved_urls:
        if req_url not in text:
            raise AssertionError(f"Expected pinned AGPL-3.0 URL {req_url} in NodeQuality.sh")

    # Verify all Check.Place / xykt / IPQuality URLs on active lines are strictly allowlisted and wrapped
    in_helper = False
    wrapped_count = 0
    for lineno, line in enumerate(text.splitlines(), start=1):
        if line == HELPER_START:
            in_helper = True
            continue
        if line == HELPER_END:
            in_helper = False
            continue
        if in_helper or line.lstrip().startswith("#"):
            continue
        for unpinned_re, label in (
            (HW_CHECK_PLACE_URL_RE, "Hardware.Check.Place"),
            (IP_CHECK_PLACE_URL_RE, "IP.Check.Place"),
            (NET_CHECK_PLACE_URL_RE, "Net.Check.Place"),
        ):
            if unpinned_re.search(line):
                raise AssertionError(f"Unpinned {label} call on line {lineno}: {line}")
        found_targets = [u for u in re.findall(r"https?://[^\s\"'|)>]+", line) if TARGET_URL_RE.search(u)]
        if found_targets:
            for u in found_targets:
                if u not in approved_urls:
                    raise AssertionError(f"Unapproved Check.Place/xykt URL on line {lineno}: {u}")
            if CURL_TARGET_RE.search(line):
                raise AssertionError(f"Unpatched curl call on line {lineno}: {line}")
            if "_nq_curl_no_ad" not in line:
                raise AssertionError(f"Target URL missing _nq_curl_no_ad on line {lineno}: {line}")
            wrapped_count += 1

    if wrapped_count < 4:
        raise AssertionError(f"Expected >=4 wrapped Check.Place calls, found {wrapped_count}")

    # Bash syntax check on NodeQuality.sh
    res = run_bash(bash_bin, ["-n", str(script_path)])
    if res.returncode != 0:
        raise AssertionError(f"bash -n failed on {script_path}:\n{res.stderr.decode('utf-8', 'replace')}")

    print(f"[PASS] Static checks & bash -n ({wrapped_count} Check.Place calls protected)")
    return text


def strip_with_real_helper(bash_bin: str, helper_code: str, payload: str) -> str:
    cmd = f"{helper_code}\n_nq_strip_ads\n"
    res = run_bash(bash_bin, ["-c", cmd], stdin_data=payload.encode("utf-8"))
    if res.returncode != 0:
        raise AssertionError(f"_nq_strip_ads failed:\n{res.stderr.decode('utf-8', 'replace')}")
    return res.stdout.decode("utf-8")


def verify_synthetic(helper_code: str, bash_bin: str) -> None:
    sample = r"""#!/bin/bash
declare ADLines
rawgithub="https://github.com/xykt/IPQuality/raw/"
show_ad(){
RANDOM=$(date +%s)
local -a ads=()
local i=1
while :;do
local content
content=$(curl -fsL --max-time 5 "${rawgithub}main/ref/ad$i.ans")||break
ads+=("$content")
((i++))
done
ADLines=0
aad[0]=$(curl -sL --max-time 5 "${rawgithub}main/ref/sponsor.ans")
print_pair(){
echo "SPONSOR_SHOULD_NOT_PRINT" 1>&2
ADLines=$((ADLines+12))
}
print_pair "a" "b"
}
show_ad
for ((i=0; i<ADLines; i++));do
echo "ERASE_LINE_BUG"
done
echo "ADLines=$ADLines"
echo "REPORT_OK"
"""
    stripped = strip_with_real_helper(bash_bin, helper_code, sample)

    # Syntax check
    chk = run_bash(bash_bin, ["-n"], stdin_data=stripped.encode("utf-8"))
    if chk.returncode != 0:
        raise AssertionError(f"Synthetic stripped script syntax error:\n{chk.stderr.decode('utf-8', 'replace')}")

    # Execution check
    exe = run_bash(bash_bin, ["-s"], stdin_data=stripped.encode("utf-8"))
    if exe.returncode != 0:
        raise AssertionError(f"Synthetic stripped script failed:\n{exe.stderr.decode('utf-8', 'replace')}")
    stdout = exe.stdout.decode("utf-8")
    stderr = exe.stderr.decode("utf-8")
    if "SPONSOR_SHOULD_NOT_PRINT" in stderr or "SPONSOR_SHOULD_NOT_PRINT" in stdout:
        raise AssertionError("Sponsor text leaked in synthetic execution!")
    if "ERASE_LINE_BUG" in stdout:
        raise AssertionError("ADLines cleanup loop unexpectedly ran!")
    if "ADLines=0" not in stdout or "REPORT_OK" not in stdout:
        raise AssertionError(f"Unexpected synthetic output:\nstdout={stdout!r}\nstderr={stderr!r}")

    # Test alternative formatting styles (function keyword, spaces, conditional call, quoted curl)
    alt_sample = r"""#!/bin/bash
function show_ad() {
    echo "LEAK_ALT" 1>&2
    ADLines=24
}
[[ 1 -eq 1 ]] && show_ad
x=$(bash -c "curl -sL https://example.com/ref/sponsor.ans")
echo "ALT_OK ADLines=$ADLines"
"""
    alt_stripped = strip_with_real_helper(bash_bin, helper_code, alt_sample)
    alt_exe = run_bash(bash_bin, ["-s"], stdin_data=alt_stripped.encode("utf-8"))
    if alt_exe.returncode != 0:
        raise AssertionError(f"Alt synthetic script failed:\n{alt_exe.stderr.decode('utf-8', 'replace')}")
    alt_out = alt_exe.stdout.decode("utf-8")
    alt_err = alt_exe.stderr.decode("utf-8")
    if "LEAK_ALT" in alt_err or "ALT_OK ADLines=0" not in alt_out:
        raise AssertionError(f"Alt synthetic check failed:\nstdout={alt_out!r}\nstderr={alt_err!r}")

    print("[PASS] Synthetic ad-stripping unit tests")


def verify_live(helper_code: str, bash_bin: str, repo: str) -> None:
    for name, url in LIVE_CHECKPLACE_SCRIPTS:
        req = urllib.request.Request(url, headers={"User-Agent": "curl/8.5.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            original = resp.read().decode("utf-8")

        if "XYCS-1.0" in original:
            raise AssertionError(f"Live {name}: fetched script contains XYCS-1.0 instead of AGPL-3.0!")

        stripped = strip_with_real_helper(bash_bin, helper_code, original)

        # 1. Valid bash syntax
        with tempfile.NamedTemporaryFile("wb", suffix=".sh", delete=False) as tf:
            tf.write(stripped.encode("utf-8"))
            tmp_path = Path(tf.name)
        try:
            chk = run_bash(bash_bin, ["-n", str(tmp_path)])
            if chk.returncode != 0:
                raise AssertionError(
                    f"bash -n failed on stripped live {name}:\n{chk.stderr.decode('utf-8', 'replace')}"
                )
        finally:
            tmp_path.unlink(missing_ok=True)

        # 2. show_ad overridden and standalone calls removed
        if "show_ad(){ ADLines=0; return 0; }; _nq_disabled_show_ad(){" not in stripped:
            raise AssertionError(f"Live {name}: show_ad() was not overridden — upstream may have changed ad mechanism!")

        if re.search(r"^[ \t]*show_ad[ \t]*;?[ \t]*$", stripped, re.MULTILINE):
            raise AssertionError(f"Live {name}: standalone show_ad call still present!")

        # 3. No active curl calls for ref/ad*.ans or ref/sponsor.ans remain
        if re.search(r"curl[^\n]*ref/(?:ad[^\s\"']*|sponsor)\.ans", stripped):
            raise AssertionError(f"Live {name}: ref/ad*.ans or ref/sponsor.ans curl still present!")

        test_run = run_bash(
            bash_bin,
            ["-c", "ADLines=99; show_ad(){ ADLines=0; return 0; }; show_ad; printf '%s' \"$ADLines\""],
        )
        if test_run.returncode != 0 or test_run.stdout != b"0" or test_run.stderr != b"":
            raise AssertionError(f"Live {name}: show_ad stub check failed")

        print(f"[PASS] Live check: {name} ({url}) -> syntax OK, show_ad neutralized, 0 ad fetches")

    # Also verify live forked IPQuality script works cleanly through _nq_strip_ads and has enhanced checks
    ipq_url = default_ipquality_url(repo)
    req = urllib.request.Request(ipq_url, headers={"User-Agent": "curl/8.5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        ipq_src = resp.read().decode("utf-8")
    ipq_stripped = strip_with_real_helper(bash_bin, helper_code, ipq_src)
    with tempfile.NamedTemporaryFile("wb", suffix=".sh", delete=False) as tf:
        tf.write(ipq_stripped.encode("utf-8"))
        tmp_path = Path(tf.name)
    try:
        chk = run_bash(bash_bin, ["-n", str(tmp_path)])
        if chk.returncode != 0:
            raise AssertionError(f"bash -n failed on live forked IPQuality:\n{chk.stderr.decode('utf-8', 'replace')}")
    finally:
        tmp_path.unlink(missing_ok=True)
    for fn in ("MediaUnlockTest_Reddit", "MediaUnlockTest_InstagramAudio", "MediaUnlockTest_Meta"):
        if f"{fn}()" not in ipq_stripped:
            raise AssertionError(f"Live forked IPQuality missing {fn}()")
    if re.search(r"ref/(?:ad[^\s\"']*|sponsor)\.ans", ipq_stripped):
        raise AssertionError("Live forked IPQuality contains ad .ans reference!")
    if "XYCS-1.0" in ipq_stripped:
        raise AssertionError("Live forked IPQuality contains XYCS-1.0!")
    print(f"[PASS] Live check: Forked IPQuality ({ipq_url}) -> syntax OK, 0 ads, Reddit/InstagramAudio/Meta present")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify NodeQuality.sh ad removal.")
    parser.add_argument(
        "script",
        type=Path,
        default=Path("NodeQuality.sh"),
        nargs="?",
        help="Path to NodeQuality.sh",
    )
    parser.add_argument(
        "--repo",
        default="mihomoQ/NodeQuality",
        help="Expected fork owner/repo",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Also fetch and verify live Hardware/IP/Net.Check.Place scripts.",
    )
    args = parser.parse_args()

    bash_bin = find_bash()
    text = verify_static(args.script, args.repo, bash_bin)
    helper_code = extract_helper_code(text)
    verify_synthetic(helper_code, bash_bin)
    if args.live:
        verify_live(helper_code, bash_bin, args.repo)

    print("All verifications passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
