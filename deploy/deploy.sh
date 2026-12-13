#!/usr/bin/env bash
set -euo pipefail

repo="$HOME/eden-src/Behind-the-Mask"
state="$HOME/.local/share/behind-the-mask"
mkdir -p "$state/releases"
git -C "$repo" fetch --no-tags origin main
revision=$(git -C "$repo" rev-parse FETCH_HEAD)

previous=$(readlink "$state/current" || true)
if [[ -n "$previous" && "${previous##*/}" == "$revision" ]]; then
    exit 0
fi

release="$state/releases/$revision"
if [[ ! -d "$release" ]]; then
    staging=$(mktemp -d "$state/releases/.staging.XXXXXX")
    trap 'find "$staging" -depth -delete' EXIT
    git -C "$repo" archive "$revision" | tar -x -C "$staging"
    (cd "$staging" && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -q)
    mv -T "$staging" "$release"
    trap - EXIT
fi

activate() {
    ln -sfn "$1" "$state/current.next"
    mv -Tf "$state/current.next" "$state/current"
}

activate "$release"
if systemctl --user restart behind-the-mask-web.service &&
    curl --silent --show-error --fail --retry 5 --retry-all-errors --max-time 3 \
        http://192.168.0.16:8765/api/health >/dev/null &&
    systemctl --user is-active --quiet behind-the-mask-web.service; then
    echo "Deployed $revision"
    exit 0
fi

if [[ -n "$previous" ]]; then
    activate "$previous"
    systemctl --user restart behind-the-mask-web.service
else
    systemctl --user stop behind-the-mask-web.service
    unlink "$state/current"
fi
echo "Deployment failed for $revision" >&2
exit 1
