"""用同一份队伍与手法分别运行本项目（期望伤害）与 gcsim（N 次迭代的平均），对比各角色伤害与能量。

用法：python scripts/compare_gcsim.py examples/gcsim/skirk_team.json [--iterations N] [--detail] [--random-crit]
gcsim 可执行文件取环境变量 GCSIM，默认 ../gcsim/bin/gcsim（在 gcsim 仓库中 go build -o bin/gcsim ./cmd/gcsim）。
默认把全员暴击率拉满，使两边每段伤害都是确定值；--random-crit 保留原始暴击。
gcsim 关闭了打击停顿（hitlag=false），切人耗时 12 帧，敌人 90 级、全抗 10%，位于角色前方。
运行目录保存在 .cache/gcsim/ 下，可用 gcsim -c config.txt -sample sample.json 查看逐帧日志。
Spec: {"name", "party": [{"key", "cons", "talents": [n,s,b], "weapon": [key, refine], "sets": {key: n},
        "main": {sands, goblet, circlet}, "subs": {ours-stat: percent-or-flat}, "gcsim_params": "...",
                 "gcsim_actions": {ours-action: gcsim-action}, "start_hp_ratio": 0.45}],
       "rotation": [[actor, action, ...], ["wait", frames], ["pick_up_crystallize", element]], "gcsim_options": "...", "states": {...}}
"""
import json, math, subprocess, sys, tempfile
from pathlib import Path

import os
ROOT = Path(__file__).resolve().parent.parent
GCSIM = Path(os.environ.get('GCSIM', ROOT.parent / 'gcsim' / 'bin' / 'gcsim'))
sys.path.insert(0, str(ROOT / 'src'))

MAIN_VALUES = {'attack_percent': ('atk%', .466), 'hp_percent': ('hp%', .466), 'defense_percent': ('def%', .583),
               'elemental_mastery': ('em', 186.5), 'energy_recharge': ('er', .518), 'crit_rate': ('cr', .311),
               'crit_damage': ('cd', .622), 'healing_bonus': ('heal', .359), 'physical_damage_bonus': ('phys%', .583)}
for element in ('pyro', 'hydro', 'cryo', 'electro', 'anemo', 'geo', 'dendro'):
    MAIN_VALUES[f'{element}_damage_bonus'] = (f'{element}%', .466)
SUB_KEYS = {'hp_percent': 'hp%', 'attack_percent': 'atk%', 'defense_percent': 'def%', 'flat_hp': 'hp',
            'flat_attack': 'atk', 'flat_defense': 'def', 'elemental_mastery': 'em', 'energy_recharge': 'er',
            'crit_rate': 'cr', 'crit_damage': 'cd', 'healing_bonus': 'heal'}
FLAT = {'flat_hp', 'flat_attack', 'flat_defense', 'elemental_mastery'}
GCSIM_ACTIONS = {'normal': 'attack', 'charged_attack': 'charge', 'skill': 'skill', 'skill_hold': 'skill[hold=1]',
                 'burst': 'burst', 'dash': 'dash', 'jump': 'jump', 'high_plunge': 'high_plunge'}


def gcsim_action(action):
    """本项目动作名 → gcsim 动作；``walk_<帧数>`` 对应 ``walk[f=帧数]``。"""
    if action.startswith('walk_') and action[5:].isdigit():
        return f'walk[f={action[5:]}]'
    return GCSIM_ACTIONS.get(action, action)


def gcsim_config(spec, duration, iterations):
    lines = []
    for m in spec['party']:
        k = m['key']
        n, s, b = m.get('talents', [10, 10, 10])
        # 开场生命值：本项目先算出生命值上限再按比例写成 gcsim 的绝对值参数（见 ours()）。
        start = f' +params=[start_hp={round(m["start_hp"])}]' if 'start_hp' in m else ''
        lines.append(f'{k} char lvl=90/90 cons={m.get("cons", 0)} talent={n},{s},{b}{start} {m.get("gcsim_char", "")};')
        w, r = m['weapon']
        lines.append(f'{k} add weapon="{w}" refine={r} lvl=90/90 {m.get("gcsim_weapon", "")};')
        for key, count in m.get('sets', {}).items():
            lines.append(f'{k} add set="{key}" count={count} {m.get("gcsim_set", "")};')
        mains = ['hp=4780', 'atk=311']
        for slot in ('sands', 'goblet', 'circlet'):
            name, value = MAIN_VALUES[m['main'][slot]]
            mains.append(f'{name}={value}')
        lines.append(f'{k} add stats {" ".join(mains)};')
        subs = [f'{SUB_KEYS[stat]}={value if stat in FLAT else value / 100:g}' for stat, value in m.get('subs', {}).items()]
        if subs:
            lines.append(f'{k} add stats {" ".join(subs)};')
    lines.append(f'options iteration={iterations} swap_delay=12 hitlag=false defhalt=false duration={duration:.4f} '
                 f'{spec.get("gcsim_options", "")};')
    lines.append(spec.get('gcsim_target', 'target lvl=90 resist=0.1 radius=2 pos=0,2.4;'))
    lines.append(f'active {spec["party"][0]["key"]};')
    # gcsim 脚本在动作开始后立即执行下一句，pick_up_crystallize 因而发生在下一动作开始时；本项目在前一动作可衔接
    # 时（即下一动作开始的同一帧）拾取。为对齐，把拾取写在下一动作之后。
    pickups = []
    for step in spec['rotation']:
        if step[0] == 'wait':
            lines.extend(pickups)
            pickups = []
            lines.append(f'wait({step[1]});')
        elif step[0] == 'pick_up_crystallize':
            pickups.append(f'pick_up_crystallize("{step[1]}");')
        else:
            actor, *actions = step
            # 角色可在 spec 中用 gcsim_actions 覆盖动作名（例如弓角色的重击在 gcsim 中为 aim）。
            override = next((m.get('gcsim_actions', {}) for m in spec['party'] if m['key'] == actor), {})
            names = [override.get(a, gcsim_action(a)) for a in actions]
            if pickups:
                lines.append(f'{actor} {names[0]};')
                lines.extend(pickups)
                pickups, names = [], names[1:]
            if names:
                lines.append(f'{actor} {", ".join(names)};')
    lines.extend(pickups)
    return '\n'.join(lines) + '\n'


def ours(spec, work):
    from gi_simulator.battle.config import load_battle_config
    from gi_simulator import simulate_battle
    party = []
    for m in spec['party']:
        n, s, b = m.get('talents', [10, 10, 10])
        party.append({'constellation': m.get('cons', 0), 'character': {'id': m['key'], 'level': 90, 'ascension': 6},
                      'artifacts': {'mode': 'manual', 'main_stats': m['main'], 'substats': m.get('subs', {}),
                                    'sets': m.get('sets', {})},
                      'weapon': {'key': m['weapon'][0], 'level': 90, 'ascension': 6, 'refinement': m['weapon'][1]},
                      'talents': {'normal': n, 'skill': s, 'burst': b}})
    team = {'party': party, **spec.get('team', {})}
    steps = []
    for step in spec['rotation']:
        if step[0] == 'wait':
            steps.append({'wait_seconds': step[1] / 60})
        elif step[0] == 'pick_up_crystallize':
            steps.append({'pick_up_crystallize': step[1]})
        else:
            steps.append({'actor': step[0], 'actions': [a.split('[')[0] for a in step[1:]]})
    (work / 'team.json').write_text(json.dumps(team))
    (work / 'seq.json').write_text(json.dumps({'rotations': [{'name': spec['name'], 'steps': steps}]}))
    (work / 'run.json').write_text(json.dumps({'team': 'team.json', 'sequence': 'seq.json', 'damage_mode': 'expected',
                                               'log_mode': 'full', 'seed': 0}))
    request = load_battle_config(work / 'run.json')
    ratios = {m['key']: m['start_hp_ratio'] for m in spec['party'] if 'start_hp_ratio' in m}
    if ratios:
        # 开场血量比例（gcsim 的 start_hp%）：其余队员满血。
        from gi_simulator import ActionRequest, Skill
        from gi_simulator.catalog.references import resolve_character_id
        from gi_simulator.engine.member_stats import resolve_member_stats
        from gi_simulator.models.health import HealthState
        probe = ActionRequest(party=request.party, action=Skill(name='probe', multiplier=0, element='none'))
        for i, member in enumerate(request.party):
            hp = resolve_member_stats(probe, i)['hp']
            ratio = next((r for key, r in ratios.items() if resolve_character_id(key) == member.character.id), 1)
            request.health_states[member.character.id] = HealthState(current=hp * ratio, maximum=hp)
            for m in spec['party']:
                if resolve_character_id(m['key']) == member.character.id and 'start_hp_ratio' in m:
                    m['start_hp'] = hp * ratio
    return simulate_battle(request)


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    if '--random-crit' not in sys.argv:
        # 暴击率拉满：两边每段伤害都确定，消除 gcsim 的抽样噪声。
        for m in spec['party']:
            m.setdefault('subs', {})['crit_rate'] = 200
    iterations = int(sys.argv[sys.argv.index('--iterations') + 1]) if '--iterations' in sys.argv else 300
    cache = ROOT / '.cache' / 'gcsim'
    cache.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='cmp_', dir=cache))
    result = ours(spec, work)
    if not result.completed:
        print('OURS FAILED:', result.error)
        return
    frames = result.duration_frames
    config = gcsim_config(spec, frames / 60, iterations)
    (work / 'config.txt').write_text(config)
    out = subprocess.run([str(GCSIM), '-c', 'config.txt', '-out', 'out.json'], cwd=work, capture_output=True, text=True)
    if out.returncode or not (work / 'out.json').exists():
        print(out.stdout[-2000:], out.stderr[-2000:])
        return
    g = json.loads((work / 'out.json').read_text())
    stats = g['statistics']
    # gcsim 输出短名（如 raiden），按队伍顺序换回本项目的键。
    names = [m['key'] for m in spec['party']]
    duration = stats['duration']['mean']
    print(f'== {spec["name"]}: ours {frames} frames, gcsim {duration * 60:.0f} frames ({iterations} it) work={work.name}')
    if stats.get('failed_actions'):
        print('gcsim failed actions:', {k: v['mean'] for f in stats['failed_actions'] for k, v in f.items() if v['mean']})
    ids = {}
    from gi_simulator.catalog.references import resolve_character_id
    for m in spec['party']:
        ids[m['key']] = resolve_character_id(m['key'])
    total_ours = result.total_damage
    total_g = stats['total_damage']['mean']
    print(f'{"total":>24} ours {total_ours:12.0f}  gcsim {total_g:12.0f}  diff {100 * (total_ours / total_g - 1):+6.2f}%')
    by_skill = {}
    for e in result.logs:
        if e.kind == 'damage':
            key = (e.actor, e.details['skill'])
            by_skill.setdefault(key, [0, 0])
            by_skill[key][0] += e.details['amount']
            by_skill[key][1] += 1
    for i, name in enumerate(names):
        mine = result.damage_by_character.get(ids[name], 0)
        theirs = stats['character_dps'][i]['mean'] * duration
        print(f'{name:>24} ours {mine:12.0f}  gcsim {theirs:12.0f}  diff {100 * (mine / theirs - 1) if theirs else 0:+6.2f}%')
        if '--detail' in sys.argv:
            src = stats['source_dps'][i]['sources']
            cnt = stats['source_damage_instances'][i]['sources']
            for ability in sorted(src, key=lambda a: -src[a]['mean']):
                print(f'{"":>28} gcsim {ability:40} {src[ability]["mean"] * duration:10.0f}  x{cnt.get(ability, {}).get("mean", 0):.2f}')
            for (source, skill), (amount, count) in sorted(by_skill.items(), key=lambda kv: -kv[1][0]):
                if str(source) == str(ids[name]):
                    print(f'{"":>28} ours  {skill:40} {amount:10.0f}  x{count}')
    energy = {m['key']: result.final_state['equipment'][str(ids[m['key']])].get('energy') for m in spec['party']}
    g_energy = {names[i]: s['ending_energy']['mean'] for i, s in enumerate(stats['end_stats'])}
    print('ending energy ours', {k: round(v, 1) if v is not None else v for k, v in energy.items()}, 'gcsim', {k: round(v, 1) for k, v in g_energy.items()})


if __name__ == '__main__':
    main()
