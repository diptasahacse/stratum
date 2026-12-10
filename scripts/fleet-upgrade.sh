#!/usr/bin/env bash
# Upgrade Stratum in many repositories at once and open one pull request per repository.
#
#   scripts/fleet-upgrade.sh repos.txt            # repos.txt: one "owner/name" (GitHub) per line
#
# Needs: git, python3, and the GitHub CLI (`gh`) authenticated with permission to push branches.
# Every repository keeps its config, memory, approvals and documents; only the engine, templates,
# skills, roles, adapters and WORKFLOW.md are refreshed (install.py --upgrade).
set -euo pipefail

LIST="${1:?usage: fleet-upgrade.sh repos.txt}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="$(python3 "$HERE/kit/.stratum/bin/stratum.py" --version | awk '{print $2}')"
WORK="$(mktemp -d)"
BRANCH="chore/stratum-upgrade-$VERSION"

while IFS= read -r repo; do
  [ -z "$repo" ] && continue
  case "$repo" in \#*) continue ;; esac
  echo "==> $repo"
  dir="$WORK/$(echo "$repo" | tr '/' '_')"
  gh repo clone "$repo" "$dir" -- --quiet
  (
    cd "$dir"
    if [ ! -d .stratum ]; then echo "   no .stratum/ - skipped"; exit 0; fi
    git checkout -q -b "$BRANCH"
    python3 "$HERE/install.py" . --upgrade >/dev/null
    python3 .stratum/bin/stratum.py lint --ci >/dev/null || true
    if git diff --quiet && [ -z "$(git status --porcelain)" ]; then echo "   already up to date"; exit 0; fi
    git add -A
    git commit -q -m "chore: upgrade Stratum to $VERSION"
    git push -q -u origin "$BRANCH"
    gh pr create --title "chore: upgrade Stratum to $VERSION" \
      --body "Automated upgrade of the Stratum engine, templates, skills, roles and adapters to $VERSION.
Config, memory, approvals and documents are unchanged. Review the CI result before merging." >/dev/null
    echo "   PR opened"
  )
done < "$LIST"
rm -rf "$WORK"
