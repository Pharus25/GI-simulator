#!/usr/bin/env bash
# 把任务派给 agy CLI 执行，流程见 DELEGATION.md。
#
#   scripts/agy_task.sh new    <任务名>                      建 worktree（分支 agy/<任务名>）并链接数据目录
#   scripts/agy_task.sh run    <任务名> <说明文件> [模型]     在该 worktree 里运行 agy，打印 JSON 结果
#   scripts/agy_task.sh resume <任务名> <对话ID> <说明文件> [模型]  续上原对话返工
#   scripts/agy_task.sh clean  <任务名>                      删除 worktree 和分支
#
# 默认模型 claude-sonnet-5-5-medium；交叉核对用 gemini-4-hydrogen-medium，效果不好再换 gemini-4-hydrogen-high。
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
PY="$HOME/miniconda3/envs/py312/bin/python"
AGY="$HOME/.local/bin/agy"
DEFAULT_MODEL="claude-sonnet-5-5-medium"
GCSIM="$(cd "$REPO/.." && pwd)/gcsim"

worktree() { echo "$(cd "$REPO/.." && pwd)/$(basename "$REPO")-agy-$1"; }

# headless 模式无法弹窗确认，命令只能靠放行列表；文件编辑由 accept-edits 放行。
settings() {
  cat <<JSON
{"permissions":{"allow":["command($PY)","command(git status)","command(git diff)","command(git log)","command(git show)","command(grep)","command(rg)","command(ls)","command(cat)","command(head)","command(tail)","command(wc)"]}}
JSON
}

run_agy() {  # <worktree> <说明文件> <模型> [额外参数...]
  local wt="$1" brief="$2" model="$3"; shift 3
  local add_dir=()
  [[ -d "$GCSIM" ]] && add_dir=(--add-dir "$GCSIM")
  cd "$wt"
  "$AGY" -p "$(cat "$brief")" --model "$model" --mode accept-edits \
    --settings "$(settings)" "${add_dir[@]}" "$@" \
    --output-format json --print-timeout 45m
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
