#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$HOME/idol-chatbot"
exec 9>.git/deploy.lock
flock -w 180 9
action=$1
sha=$2
[[ $sha =~ ^[a-f0-9]{40}$ ]]
state=.git/pending-deployment
image=ghcr.io/juankimhaenet-max/idol-chatbot

# .env의 자격 증명은 읽어 실행하지 않고 배포 정보 두 줄만 갱신한다.
set_version() {
    [[ $1 =~ ^[a-f0-9]{40}$ && $2 =~ ^[0-9TZ:-]+$ ]]
    sed -i -e '/^GIT_SHA=/d' -e '/^DEPLOYED_AT=/d' .env
    printf 'GIT_SHA=%s\nDEPLOYED_AT=%s\n' "$1" "$2" >> .env
}

start_stack() {
    docker compose config -q
    docker compose up -d --no-build --pull never --force-recreate --wait --wait-timeout 240
    curl -fsS --retry 5 --retry-all-errors --max-time 5 http://127.0.0.1:8001/health
    curl -fsS --max-time 5 http://127.0.0.1:8001/version |
        python3 -c 'import json,sys; sys.exit(json.load(sys.stdin)["git_sha"] != sys.argv[1])' "$1"
}

case "$action" in
    deploy)
        test ! -e "$state"
        git diff --quiet HEAD --
        git fetch origin main
        test "$(git rev-parse origin/main)" = "$sha"
        previous=$(sed -n 's/^GIT_SHA=//p' .env)
        timestamp=$(sed -n 's/^DEPLOYED_AT=//p' .env)
        docker image inspect "$image:$previous" >/dev/null
        # 최초 GHCR 공개 전까지 기존 컨테이너를 유지한다.
        for attempt in {1..24}; do
            if docker pull "$image:$sha"; then break; fi
            if (( attempt == 24 )); then exit 1; fi
            sleep 10
        done
        test "$(docker image inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}}' "$image:$sha")" = "$sha"
        git fetch origin main
        test "$(git rev-parse origin/main)" = "$sha"
        printf '%s %s %s %s\n' "$sha" "$(git rev-parse HEAD)" "$previous" "$timestamp" > "$state"
        git switch main
        git merge --ff-only "$sha"
        test "$(git rev-parse HEAD)" = "$sha"
        set_version "$sha" "$(date -u +%FT%TZ)"
        start_stack "$sha"
        ;;
    rollback|confirm)
        if [[ ! -f $state && $action == rollback ]]; then exit 0; fi
        read -r pending previous_commit previous timestamp < "$state"
        test "$pending" = "$sha"
        if [[ $action == rollback ]]; then
            git switch --detach "$previous_commit"
            set_version "$previous" "$timestamp"
            start_stack "$previous"
            echo "Restored $previous"
        fi
        rm -- "$state"
        ;;
    *) exit 2 ;;
esac
