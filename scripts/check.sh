#!/usr/bin/env bash
# 用 py312 环境运行检查，完整输出写入 .claude_out/，供 Claude 直接读取。
# 用法：bash scripts/check.sh [all|env|test|examples|docs|bench] [传给 pytest 的参数...]
#   all（默认）：环境 + 完整测试 + 示例 + 机制文档同步检查
#   test tests/test_battle.py -x：只跑指定测试
#   bench：示例战斗计时与性能热点（不包含在 all 中）
# 可用 GI_PYTHON=/path/to/python 覆盖解释器。
set -u
cd "$(dirname "$0")/.."
PY="${GI_PYTHON:-$HOME/miniconda3/envs/py312/bin/python}"
OUT=.claude_out
mkdir -p "$OUT"
mode="${1:-all}"; [ $# -gt 0 ] && shift

run_env() {
  {
    echo "# $(date '+%F %T')"
    echo "python: $PY"
    "$PY" --version
    "$PY" -c "import pydantic, enka, pytest; print('pydantic', pydantic.VERSION, '| pytest', pytest.__version__)"
    "$PY" -c "import gi_simulator, os; print('gi_simulator:', os.path.dirname(gi_simulator.__file__))"
  } > "$OUT/env.txt" 2>&1
  echo "env      -> $OUT/env.txt (exit $?)"; tail -3 "$OUT/env.txt"
}

run_test() {
  "$PY" -m pytest -q "$@" > "$OUT/tests.txt" 2>&1
  local code=$?
  echo "tests    -> $OUT/tests.txt (exit $code)"; tail -1 "$OUT/tests.txt"
}

run_examples() {
  {
    echo "## python -m examples.reactions"; "$PY" -m examples.reactions; echo "exit $?"
    echo; echo "## python scripts/run_battle.py"; "$PY" scripts/run_battle.py; echo "exit $?"
    echo; echo "## summary of .cache/battle/result.json"
    "$PY" - <<'PYEOF'
import json
r = json.load(open('.cache/battle/result.json', encoding='utf-8'))
print({k: r.get(k) for k in ('completed', 'seed', 'duration_frames', 'total_damage', 'dps', 'error')})
print('by_character', r.get('damage_by_character'))
PYEOF
    echo; echo "## same configuration in sampled mode -> $OUT/sampled_result.json"
    "$PY" - <<'PYEOF'
import sys
sys.path.insert(0, 'src')
from gi_simulator import simulate_battle
from gi_simulator.battle.config import _read_run, _compile
request = _compile(_read_run('examples/battle.run.json')).model_copy(update={'damage_mode': 'sampled'})
result = simulate_battle(request)
open('.claude_out/sampled_result.json', 'w', encoding='utf-8').write(result.model_dump_json(indent=2) + '\n')
print(f'completed={result.completed} damage={result.total_damage:.2f} DPS={result.dps:.2f}')
PYEOF
  } > "$OUT/examples.txt" 2>&1
  echo "examples -> $OUT/examples.txt"; tail -2 "$OUT/examples.txt"
}

run_docs() {
  "$PY" scripts/generate_mechanism_docs.py --check > "$OUT/docs.txt" 2>&1
  local code=$?
  echo "docs     -> $OUT/docs.txt (exit $code)"; tail -1 "$OUT/docs.txt"
}

run_bench() {
  "$PY" scripts/benchmark_battle.py "$@" > "$OUT/benchmark.txt" 2>&1
  local code=$?
  echo "bench    -> $OUT/benchmark.txt (exit $code)"; head -4 "$OUT/benchmark.txt"
}

case "$mode" in
  env) run_env ;;
  test) run_test "$@" ;;
  examples) run_examples ;;
  docs) run_docs ;;
  bench) run_bench "$@" ;;
  all) run_env; run_test "$@"; run_examples; run_docs ;;
  *) echo "unknown mode: $mode"; exit 2 ;;
esac
echo "done: $(date '+%T')"
