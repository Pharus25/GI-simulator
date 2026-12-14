"""逐段对照：python scripts/gcsim_hits.py <.cache/gcsim/cmp_* 目录> [角色键片段] [--buffs]。

在 compare_gcsim.py 留下的运行目录中生成 gcsim 单次样本（sample.json），与本项目同一手法的每段伤害按顺序并排列出；
帧号已扣除 gcsim 的 1 帧起始偏移。--buffs 另列两边本段生效的增益。
"""
import json, os, re, sys, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))
GCSIM = Path(os.environ.get('GCSIM', ROOT.parent / 'gcsim' / 'bin' / 'gcsim'))
from gi_simulator.battle.config import load_battle_config
from gi_simulator import BattleRequest, simulate_battle
w = Path(sys.argv[1]); flt = sys.argv[2] if len(sys.argv) > 2 else ''
if not (w / 'sample.json').exists():
    subprocess.run([str(GCSIM), '-c', 'config.txt', '-sample', 'sample.json', '-gz=false'], cwd=w, capture_output=True)
g = json.load(open(w / 'sample.json'))
# gcsim 把旅行者命名为 lumine<元素> / aether<元素>，本项目统一为 traveler<元素>。
names = [re.sub('^(lumine|aether)', 'traveler', c['name']) for c in g['character_details']]
gh = [(l['frame'] - 1, names[l['char_index']], l['logs']['abil'], l['logs']['damage'],
       {k: v for k, v in l['logs'].items() if isinstance(v, list) and k != 'pre_damage_mods'} | {'pre': l['logs'].get('pre_damage_mods')})
      for l in g['logs'] if l['event'] == 'damage']
# request.json 含受击与开场血量；旧目录没有这份文件时退回 run.json。
r = simulate_battle(BattleRequest.model_validate_json((w / 'request.json').read_text())
                    if (w / 'request.json').exists() else load_battle_config(w / 'run.json'))
from gi_simulator.catalog.references import resolve_character_id
idn = {resolve_character_id(n): n for n in names}
oh = [(e.frame, idn.get(e.actor, e.actor), e.details['skill'], e.details['amount'], e.details.get('buff_usages'))
      for e in r.logs if e.kind == 'damage']
show = '--buffs' in sys.argv
for name in names:
    if flt and flt not in name: continue
    a = [h for h in gh if h[1] == name and h[3] > 0 and h[2] != 'Hurt']; b = [h for h in oh if h[1] == name and h[3] > 0]
    print(f'--- {name}: gcsim {len(a)} hits, ours {len(b)} hits')
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else None; y = b[i] if i < len(b) else None
        ratio = f'{y[3] / x[3]:.4f}' if x and y else ''
        print(f'  {x[0] if x else "":>5} {x[2][:28] if x else "":28} {x[3] if x else 0:10.0f} | {y[0] if y else "":>5} {y[2][:22] if y else "":22} {y[3] if y else 0:10.0f}  {ratio}')
        if show:
            if x: print('       G', json.dumps(x[4], ensure_ascii=False)[:600])
            if y: print('       O', [(u['name'], u['values']) for u in (y[4] or [])])
