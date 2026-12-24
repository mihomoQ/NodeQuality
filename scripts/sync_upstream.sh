#!/usr/bin/env bash
set -euo pipefail

UPSTREAM_URL="${UPSTREAM_URL:-https://github.com/LloydAsp/NodeQuality.git}"
UPSTREAM_BRANCH="${UPSTREAM_BRANCH:-main}"
FORK_REPO="${FORK_REPO:-${GITHUB_REPOSITORY:-mihomoQ/NodeQuality}}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

if ! "$PYTHON_BIN" --version >/dev/null 2>&1; then
    PYTHON_BIN="python"
fi

# Ensure upstream remote points to the configured URL
if git remote get-url upstream >/dev/null 2>&1; then
    git remote set-url upstream "$UPSTREAM_URL"
else
    git remote add upstream "$UPSTREAM_URL"
fi

echo "Fetching upstream ${UPSTREAM_URL} (${UPSTREAM_BRANCH})..."
git fetch upstream "$UPSTREAM_BRANCH" --no-tags

UPSTREAM_REF="upstream/${UPSTREAM_BRANCH}"
UPSTREAM_SHA="$(git rev-parse "$UPSTREAM_REF")"
UPSTREAM_SHORT="$(git rev-parse --short "$UPSTREAM_REF")"

# Guard: require verbatim GNU AGPLv3 LICENSE (exact LF SHA-256) before merging any upstream commit
EXPECTED_AGPL_SHA256="8486a10c4393cee1c25392769ddd3b2d6c242d6ec7928e1414efff7dfb2f07ef"
if ! git cat-file -e "${UPSTREAM_REF}:LICENSE" 2>/dev/null; then
    echo "ERROR: Upstream commit ${UPSTREAM_SHORT} removed LICENSE; aborting sync." >&2
    exit 1
fi
UPSTREAM_LIC_SHA="$(git show "${UPSTREAM_REF}:LICENSE" | tr -d '\r' | sha256sum | awk '{print $1}')"
if [[ "$UPSTREAM_LIC_SHA" != "$EXPECTED_AGPL_SHA256" ]]; then
    echo "ERROR: Upstream LICENSE hash (${UPSTREAM_LIC_SHA}) != verbatim GNU AGPLv3 (${EXPECTED_AGPL_SHA256}); aborting sync." >&2
    exit 1
fi

if git merge-base --is-ancestor "$UPSTREAM_SHA" HEAD; then
    echo "Already up to date with upstream (${UPSTREAM_SHORT})."
    "$PYTHON_BIN" scripts/verify_no_ads.py NodeQuality.sh --repo "$FORK_REPO"
    exit 0
fi

COMMIT_SUMMARY="$(git log --oneline --no-decorate -n 20 "HEAD..${UPSTREAM_REF}")"
echo "New upstream commits detected (${UPSTREAM_SHORT}):"
echo "$COMMIT_SUMMARY"

set +e
git merge --no-commit --no-ff "$UPSTREAM_REF"
MERGE_RC=$?
set -e

if [[ $MERGE_RC -ne 0 ]]; then
    UNMERGED="$(git diff --name-only --diff-filter=U)"
    if [[ -z "$UNMERGED" ]]; then
        echo "ERROR: git merge failed with exit code $MERGE_RC and no unmerged files." >&2
        exit "$MERGE_RC"
    fi
    echo "Merge conflicts detected:"
    echo "$UNMERGED"
    while IFS= read -r conflict_file; do
        [[ -z "$conflict_file" ]] && continue
        if [[ "$conflict_file" != "NodeQuality.sh" && "$conflict_file" != "part/header.sh" && "$conflict_file" != "README.md" ]]; then
            echo "ERROR: Unexpected conflict in non-patched file: $conflict_file" >&2
            git merge --abort || true
            exit 1
        fi
    done <<< "$UNMERGED"
    echo "Auto-resolving NodeQuality.sh / part/header.sh / README.md and re-applying patches..."
    git checkout --theirs -- NodeQuality.sh 2>/dev/null || true
    git checkout --theirs -- part/header.sh 2>/dev/null || true
    git checkout --ours -- README.md 2>/dev/null || true
else
    # Even on a clean merge, always regenerate patched files and preserve fork README.md
    git show "${UPSTREAM_REF}:NodeQuality.sh" > NodeQuality.sh
    if git cat-file -e "${UPSTREAM_REF}:part/header.sh" 2>/dev/null; then
        git show "${UPSTREAM_REF}:part/header.sh" > part/header.sh
    fi
    git checkout HEAD -- README.md 2>/dev/null || true
fi

"$PYTHON_BIN" scripts/patch_nodequality.py NodeQuality.sh --repo "$FORK_REPO"
"$PYTHON_BIN" scripts/verify_no_ads.py NodeQuality.sh --repo "$FORK_REPO"

git add NodeQuality.sh
[[ -f part/header.sh ]] && git add part/header.sh
[[ -f README.md ]] && git add README.md

if git diff --cached --name-only | grep -q '^\.github/workflows/'; then
    echo "ERROR: Upstream changed .github/workflows/; default GITHUB_TOKEN cannot push workflow updates." >&2
    git merge --abort || true
    exit 1
fi

COMMIT_MSG=$(cat <<EOF
chore: sync upstream (${UPSTREAM_SHORT}) and remove sponsor ads

Synced from ${UPSTREAM_URL} (${UPSTREAM_BRANCH}):
${COMMIT_SUMMARY}
EOF
)

git commit -m "$COMMIT_MSG"
echo "Successfully created sync commit for upstream ${UPSTREAM_SHORT}."
