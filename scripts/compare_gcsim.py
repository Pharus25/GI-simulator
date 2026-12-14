"""用同一份队伍与手法分别运行本项目（期望伤害）与 gcsim（N 次迭代的平均），对比各角色伤害与能量。

用法：python scripts/compare_gcsim.py examples/gcsim/skirk_team.json [--iterations N] [--detail] [--random-crit] [--shields]
--shields 逐面对照护盾的生成帧、元素与吸收量。
gcsim 可执行文件取环境变量 GCSIM，默认 ../gcsim/bin/gcsim（在 gcsim 仓库中 go build -o bin/gcsim ./cmd/gcsim）。
默认把全员暴击率拉满，使两边每段伤害都是确定值；--random-crit 保留原始暴击。
gcsim 关闭了打击停顿（hitlag=false），切人耗时 12 帧，敌人 90 级、全抗 10%，位于角色前方。
运行目录保存在 .cache/gcsim/ 下，可用 gcsim -c config.txt -sample sample.json 查看逐帧日志。
Spec: {"name", "party": [{"key", "cons", "talents": [n,s,b], "weapon": [key, refine], "sets": {key: n},
        "main": {sands, goblet, circlet}, "subs": {ours-stat: percent-or-flat}, "gcsim_params": "...",
                 "gcsim_actions": {ours-action: gcsim-action}, "start_hp_ratio": 0.45, "revelation": true,
                 "variant": "aether"}],  旅行者的键 traveler<元素> 在 gcsim 中为荧，"variant": "aether" 时改写为 aether<元素>。
       "rotation": [[actor, action, ...], ["wait", frames(, gcsim_frames)], ["pick_up_crystallize", element],
                    ["hurt", amount(, element)]], "gcsim_options": "...", "states": {...}}
["hurt", 3000, "pyro"]：下一个动作带 3000 点受到的伤害（默认物理），在该动作结算完成时受击；gcsim 写成同一帧的
``hurt once``。gcsim 每份配置只能受击一次，受到伤害的增减按 gcsim 的角色实现。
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
    """本项目动作名 → gcsim 动作；``walk_<帧数>`` 对应 ``walk[f=帧数]``；``key[参数]`` 的参数原样带上
    （如 ``charged_attack[frames=24]`` → ``charge[frames=24]``）。"""
    key, bracket, params = action.partition('[')
    if action.startswith('walk_') and action[5:].isdigit():
        return f'walk[f={action[5:]}]'
    name = GCSIM_ACTIONS.get(key, key)
    if key == 'skill_hold' and 'hold_ticks=' in params and 'hold_ticks=0' not in params:
        return f'skill[{params}'  # 旅行者（风、水）：hold=1 会把水的 hold_ticks 覆盖为最大值
    if bracket and name.endswith(']'):  # skill_hold[hold_c4=1] → skill[hold=1,hold_c4=1]
        return f'{name[:-1]},{params}'
    return name + bracket + params


def gcsim_key(spec, key):
    """本项目角色键 → gcsim 角色键；只有选用空的旅行者不同。"""
    member = next((m for m in spec['party'] if m['key'] == key), {})
    return key.replace('traveler', 'aether', 1) if member.get('variant') == 'aether' else key


def gcsim_config(spec, duration, iterations):
    lines = []
    for m in spec['party']:
        k = gcsim_key(spec, m['key'])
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
    if 'hurt_frame' in spec:
        _, amount, *element = next(step for step in spec['rotation'] if step[0] == 'hurt')
        lines.append(f'hurt once interval={spec["hurt_frame"]} amount={amount},{amount} element={(element or ["physical"])[0]};')
    lines.append(f'active {gcsim_key(spec, spec["party"][0]["key"])};')
    # pick_up_crystallize 按原顺序写入：gcsim 的求值器只在前一动作可以排入下一动作时（wait 结束时）才继续执行
    # 下一句，与本项目在前一动作可衔接时拾取一致。挪到下一动作之后会推迟到那个动作的衔接点，晚于它的命中。
    for step in spec['rotation']:
        if step[0] == 'wait':
            # ["wait", 本项目帧数, gcsim 帧数]：gcsim 的 wait 从上一动作最早可取消帧起算，可另给帧数对齐。
            lines.append(f'wait({step[2] if len(step) > 2 else step[1]});')
        elif step[0] == 'hurt':
            continue
        elif step[0] == 'pick_up_crystallize':
            lines.append(f'pick_up_crystallize("{step[1]}");')
        else:
            actor, *actions = step
            # 角色可在 spec 中用 gcsim_actions 覆盖动作名（例如弓角色的重击在 gcsim 中为 aim）。
            override = next((m.get('gcsim_actions', {}) for m in spec['party'] if m['key'] == actor), {})
            lines.append(f'{gcsim_key(spec, actor)} {", ".join(override.get(a, gcsim_action(a)) for a in actions)};')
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
                      'talents': {'normal': n, 'skill': s, 'burst': b},
                      # 启示版（gcsim 默认 revelation=1；原版对照在 gcsim_char 写 +params=[revelation=0]）。
                      'revelation': m.get('revelation', False), 'variant': m.get('variant')})
    # 与 gcsim 的 target lvl=90 一致；本项目默认敌人为 110 级。
    team = {'party': party, 'enemy': {'level': 90}, **spec.get('team', {})}
    steps, hurt, actions = [], None, 0
    for step in spec['rotation']:
        if step[0] == 'wait':
            steps.append({'wait_seconds': step[1] / 60})
        elif step[0] == 'pick_up_crystallize':
            steps.append({'pick_up_crystallize': step[1]})
        elif step[0] == 'hurt':
            if hurt is not None:
                raise ValueError('gcsim supports only one "hurt" per config')
            hurt = (actions, *step[1:])
        else:
            actions += len(step) - 1
            steps.append({'actor': step[0], 'actions': list(step[1:])})
    (work / 'team.json').write_text(json.dumps(team))
    (work / 'seq.json').write_text(json.dumps({'rotations': [{'name': spec['name'], 'steps': steps}]}))
    (work / 'run.json').write_text(json.dumps({'team': 'team.json', 'sequence': 'seq.json', 'damage_mode': 'expected',
                                               'log_mode': 'full', 'seed': 0}))
    request = load_battle_config(work / 'run.json')
    if hurt is not None:
        index, amount, *element = hurt
        commands = [c for rotation in request.rotations for c in rotation.steps if c.kind == 'action']
        commands[index].incoming_damage = amount
        commands[index].incoming_element = (element or [None])[0]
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
    # 受击与开场血量不在 run.json 里；gcsim_hits.py 从这份最终请求复现同一场战斗。
    (work / 'request.json').write_text(request.model_dump_json())
    result = simulate_battle(request)
    if hurt is not None:
        spec['hurt_frame'] = next(e.frame for e in result.logs if e.kind == 'shield_damage'
                                  or e.kind == 'health' and e.details.get('reason') == 'damage')
    return result


def compare_shields(result, work, names):
    """逐面对照护盾的生成帧、元素与吸收量（gcsim 取一次抽样运行的 ``shield added`` / ``shield overridden``）。

    两边的吸收量都不含护盾强效（受击时才计入）；结晶护盾本项目按基础吸收量 × (1 + 元素精通加成) 显示。"""
    out = subprocess.run([str(GCSIM), '-c', 'config.txt', '-sample', 'sample.json'], cwd=work, capture_output=True,
                         text=True)
    if out.returncode or not (work / 'sample.json').exists():
        print(out.stdout[-2000:], out.stderr[-2000:])
        return
    sample = json.loads((work / 'sample.json').read_text())
    theirs = [(e['frame'], e['logs'].get('name'), e['logs'].get('ele'), e['logs'].get('hp'), e['logs'].get('expiry'))
              for e in sample['logs'] if e.get('msg') in ('shield added', 'shield overridden')]
    mine = []
    for e in result.logs:
        if e.kind != 'shield':
            continue
        hp = e.details['absorption'] * (1 + e.details.get('strength_bonus', 0) / 100)
        mine.append((e.frame, names.get(e.actor, e.actor), e.details['element'], hp, e.details['expires']))
    print(f'shields ours {len(mine)}  gcsim {len(theirs)}')
    for i in range(max(len(mine), len(theirs))):
        a = mine[i] if i < len(mine) else None
        b = theirs[i] if i < len(theirs) else None
        left = f'{a[0]:5} {a[1]:>16} {str(a[2]):>8} {a[3]:10.1f} exp {a[4]:5}' if a else ' ' * 54
        right = f'{b[0]:5} {str(b[1])[:28]:>28} {str(b[2]):>8} {b[3]:10.1f} exp {b[4]:5}' if b else ''
        diff = f'{100 * (a[3] / b[3] - 1):+7.2f}%' if a and b and b[3] else ''
        print(f'  ours {left} | gcsim {right} {diff}')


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
            src = stats['source_dps'][i].get('sources', {})
            cnt = stats['source_damage_instances'][i].get('sources', {})
            for ability in sorted(src, key=lambda a: -src[a]['mean']):
                print(f'{"":>28} gcsim {ability:40} {src[ability]["mean"] * duration:10.0f}  x{cnt.get(ability, {}).get("mean", 0):.2f}')
            for (source, skill), (amount, count) in sorted(by_skill.items(), key=lambda kv: -kv[1][0]):
                if str(source) == str(ids[name]):
                    print(f'{"":>28} ours  {skill:40} {amount:10.0f}  x{count}')
    if '--shields' in sys.argv:
        compare_shields(result, work, {ids[m['key']]: m['key'] for m in spec['party']})
    energy = {m['key']: result.final_state['equipment'][str(ids[m['key']])].get('energy') for m in spec['party']}
    g_energy = {names[i]: s['ending_energy']['mean'] for i, s in enumerate(stats['end_stats'])}
    print('ending energy ours', {k: round(v, 1) if v is not None else v for k, v in energy.items()}, 'gcsim', {k: round(v, 1) for k, v in g_energy.items()})


if __name__ == '__main__':
    main()
