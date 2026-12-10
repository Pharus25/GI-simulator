#!/usr/bin/env bash
# 把任务派给 agy CLI 执行，流程见 DELEGATION.md。
#
#   scripts/agy_task.sh new    <任务名>                      建 worktree（分支 agy/<任务名>）并链接数据目录
#   scripts/agy_task.sh run    <任务名> <说明文件> [模型]     在该 worktree 里运行 agy，打印 JSON 结果
#   scripts/agy_task.sh resume <任务名> <对话ID> <说明文件> [模型]  续上原对话返工
#   scripts/agy_task.sh clean  <任务名>                      删除 worktree 和分支
#
# 默认模型 gemini-4-hydrogen-medium，效果不好再换 gemini-4-hydrogen-high；Claude 模型额度小，只用于小任务。
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
PY="$HOME/miniconda3/envs/py312/bin/python"
AGY="$HOME/.local/bin/agy"
DEFAULT_MODEL="gemini-4-hydrogen-medium"
GCSIM="$(cd "$REPO/.." && pwd)/gcsim"

worktree() { echo "$(cd "$REPO/.." && pwd)/$(basename "$REPO")-agy-$1"; }

# headless 模式无法弹窗确认，命令只能靠放行列表；文件编辑由 accept-edits 放行。
# 组合命令（; && |）按每一段分别匹配，每段都要在列表里。改动时同步 AGENTS.md 里的说明。
ALLOWED=("$PY" pwd cd echo ls cat head tail wc grep rg sed sort uniq cut tr diff file stat which
  "git status" "git diff" "git log" "git show" "git ls-files" "git grep" "git branch" "git rev-parse")
settings() {
  local rules=() c
  for c in "${ALLOWED[@]}"; do rules+=("\"command($c)\""); done
  local IFS=,
  echo "{\"permissions\":{\"allow\":[${rules[*]}]}}"
}

RETRY_PROMPT='上一步你执行的命令被拒绝了（非交互运行无法确认，只放行 AGENTS.md 列出的命令；组合命令里每一段都必须在放行列表中）。不要停下：读文件、找文件改用你自带的工具，或者换成放行的命令，继续完成原任务。'
MAX_RETRY=5

agy_once() {  # <提示> <模型> [额外参数...]；只把 JSON 写到 stdout
  local prompt="$1" model="$2"; shift 2
  local add_dir=()
  [[ -d "$GCSIM" ]] && add_dir=(--add-dir "$GCSIM")
  # worktree 里的 assets 是指向主仓库的软链接，不加入工作区的话 agy 读不了。
  [[ -d "$REPO/assets" ]] && add_dir+=(--add-dir "$REPO/assets")
  "$AGY" -p "$prompt" --model "$model" --mode accept-edits \
    --settings "$(settings)" "${add_dir[@]}" "$@" \
    --output-format json --print-timeout 45m
}

json_field() { "$PY" -c 'import json,sys; d=json.loads(sys.stdin.read()); v=d.get(sys.argv[1]); print(len(v) if isinstance(v,list) else (v or ""))' "$1"; }

# 命令被拒绝时 agy 会直接结束本轮，所以自动续上原对话重试，最多 MAX_RETRY 次。打印最后一次的 JSON。
run_agy() {  # <worktree> <说明文件> <模型> [额外参数...]
  local wt="$1" brief="$2" model="$3"; shift 3
  cd "$wt"
  local out conv denied i=0 rc=0
  # agy 出错（如额度用尽，exit 3）时错误信息在 stderr，这里原样返回退出码。
  out="$(agy_once "$(cat "$brief")" "$model" "$@")" || rc=$?
  while [[ $rc -eq 0 ]]; do
    denied="$(json_field denied_actions <<<"$out")"
    [[ -z "$denied" || "$denied" == 0 || $i -ge $MAX_RETRY ]] && break
    conv="$(json_field conversation_id <<<"$out")"
    i=$((i + 1))
    echo "agy_task: 第 $i 次因命令被拒而续跑（对话 $conv）" >&2
    out="$(agy_once "$RETRY_PROMPT" "$model" -r "$conv")" || rc=$?
  done
  echo "$out"
  return $rc
}

cmd="${1:-}"; shift || true
case "$cmd" in
  new)
    name="$1"; wt="$(worktree "$name")"
    git -C "$REPO" worktree add -b "agy/$name" "$wt" HEAD
    # gitignore 的数据目录不会进 worktree，链接主仓库的副本。
    # .gitignore 里的 `/assets/` 只匹配目录，不匹配软链接，所以另在共享的 info/exclude 里忽略。
    exclude="$(git -C "$REPO" rev-parse --path-format=absolute --git-common-dir)/info/exclude"
    mkdir -p "$(dirname "$exclude")"
    for p in /assets /.cache; do
      grep -qxF "$p" "$exclude" 2>/dev/null || echo "$p" >> "$exclude"
    done
    for d in assets .cache; do
      [[ -e "$REPO/$d" && ! -e "$wt/$d" ]] && ln -s "$REPO/$d" "$wt/$d"
    done
    echo "$wt"
    ;;
  run)
    run_agy "$(worktree "$1")" "$2" "${3:-$DEFAULT_MODEL}"
    ;;
  resume)
    run_agy "$(worktree "$1")" "$3" "${4:-$DEFAULT_MODEL}" -r "$2"
    ;;
  clean)
    name="$1"
    git -C "$REPO" worktree remove --force "$(worktree "$name")"
    git -C "$REPO" branch -D "agy/$name"
    ;;
  *)
    sed -n '2,9p' "$0"; exit 1
    ;;
esac
