import json
from pathlib import Path

from gi_simulator import web
from gi_simulator.battle.config import load_battle_config
from gi_simulator.battle.runtime import simulate_battle

TEAM = {
    'party': [
        {'character': {'id': 'furina'}, 'constellation': 0, 'weapon': {'key': 'favoniussword', 'refinement': 5}},
        {'character': {'id': 'escoffier'}, 'constellation': 0, 'weapon': {'key': 'symphonistofscents'}},
    ],
}
SEQUENCE = {'rotations': [{'name': '小循环', 'steps': [
    {'actor': 'furina', 'actions': ['skill', 'burst']},
    {'actor': 'escoffier', 'actions': ['skill', 'normal', 'normal']},
    {'wait_seconds': 1},
]}]}


def test_catalog_lists_editor_data():
    data = json.loads(web.catalog())
    assert data['ok']
    furina = next(c for c in data['characters'] if c['key'] == 'furina')
    assert furina['name'] == '芙宁娜' and furina['element'] == 'hydro' and furina['weapon'] == 'sword'
    assert furina['actions'][:6] == list(web.COMMON_ACTIONS)
    skirk = next(c for c in data['characters'] if c['key'] == 'skirk')
    assert 'skill_hold' in skirk['actions'] and not any(a.startswith('flash_') for a in skirk['actions'])
    # 文本框的候选：需要手写的其他动作（不含单独某一段普攻和引擎自动切换的形态）；动作参数按适配器声明列出。
    assert skirk['more_actions'] == [] and skirk['action_labels']['flash_charged_attack'] == '七相一闪·重击'
    chasca = next(c for c in data['characters'] if c['key'] == 'chasca')
    assert chasca['more_actions'][0] == 'aimed_shot' and 'charged_shadowhunt_3' in chasca['more_actions']
    assert 'multitarget_normal' not in chasca['more_actions'] and 'skill_exit' not in chasca['actions']
    bennett = next(c for c in data['characters'] if c['key'] == 'bennett')
    assert 'skill_hold_2' in bennett['actions']
    assert not any(a.startswith('normal_attack_') for c in data['characters'] for a in c['more_actions'])
    yoimiya = next(c for c in data['characters'] if c['key'] == 'yoimiya')
    assert 'aimed_shot' in yoimiya['more_actions'] and yoimiya['action_params']['charged_attack'] == ['hold', 'kindling_travel', 'travel']
    # 每段普攻都声明的参数也挂在 normal 上。
    assert yoimiya['action_params']['normal'] == ['travel'] and 'normal' not in skirk['action_params']
    assert any(w['key'] == 'favoniussword' and w['name'] == '西风剑' for w in data['weapons'])
    assert any(s['key'] == 'goldentroupe' and s['name'] == '黄金剧团' and 4 in s['pieces'] for s in data['artifact_sets'])
    assert 'crit_rate' in data['stats']['main']['circlet'] and 'flat_hp' in data['stats']['substats']
    # 网页按词条数填副词条时，用引擎的平均档换算数值。
    averages = data['stats']['substat_averages']
    assert list(averages) == data['stats']['substats'] and averages['crit_rate'] == 3.305


def test_normal_accepts_parameters_of_every_hit():
    team = {'party': [{'character': {'id': 'klee'}}]}
    sequence = {'rotations': [{'steps': [{'actor': 'klee', 'actions': ['normal[travel=20]', 'normal[travel=20]']}]}]}
    data = json.loads(web.simulate(json.dumps(team), json.dumps(sequence)))
    assert data['ok'] and data['result']['completed'], data


def test_simulate_matches_file_config(tmp_path):
    (tmp_path / 'team.json').write_text(json.dumps(TEAM), encoding='utf-8')
    (tmp_path / 'sequence.json').write_text(json.dumps(SEQUENCE), encoding='utf-8')
    (tmp_path / 'run.json').write_text(json.dumps({'team': 'team.json', 'sequence': 'sequence.json',
                                                   'seed': 2, 'damage_mode': 'expected'}), encoding='utf-8')
    expected = simulate_battle(load_battle_config(tmp_path / 'run.json'))
    data = json.loads(web.simulate(json.dumps(TEAM), json.dumps(SEQUENCE), json.dumps({'seed': 2, 'damage_mode': 'expected'})))
    assert data['ok']
    result = data['result']
    assert result['completed'] and result['total_damage'] == expected.total_damage
    assert abs(sum(c['share'] for c in result['characters']) - 1) < 1e-9
    assert {c['name'] for c in result['characters']} <= {'芙宁娜', '爱可菲'}
    assert result['logs'] and all('buffs' in log for log in result['logs'])
    assert set(result['panels']) == {'10000089', '10000112'}


def test_simulate_reports_energy_over_time(tmp_path):
    (tmp_path / 'team.json').write_text(json.dumps(TEAM), encoding='utf-8')
    (tmp_path / 'sequence.json').write_text(json.dumps(SEQUENCE), encoding='utf-8')
    (tmp_path / 'run.json').write_text(json.dumps({'team': 'team.json', 'sequence': 'sequence.json',
                                                   'log_mode': 'full'}), encoding='utf-8')
    full = simulate_battle(load_battle_config(tmp_path / 'run.json'))
    result = json.loads(web.simulate(json.dumps(TEAM), json.dumps(SEQUENCE)))['result']
    # 网页仍只保留伤害日志，能量变化单独汇总，与完整日志里的 energy 记录逐条对应（去掉没变化的）。
    assert {log['frame'] for log in result['logs']} and 'energy' in result
    furina, escoffier = result['energy']
    assert (furina['id'], furina['max'], furina['initial']) == (10000089, 60, 60)
    for track in result['energy']:
        expected = [(e.frame, round(e.details['after'], 3)) for e in full.logs
                    if e.kind == 'energy' and e.actor == track['id'] and e.details['after'] != e.details.get('before')]
        assert [(e['frame'], e['after']) for e in track['events'] if e['change'] != 0] == expected
    burst = furina['events'][0]
    assert burst['reason'] == '施放元素爆发' and burst['change'] == -60 and burst['after'] == 0
    pickup = next(e for e in furina['events'] if e['reason'] == '拾取元素微粒')
    assert pickup['source'] in (10000089, 10000112) and pickup['count'] > 0 and pickup['element']
    # 爱可菲开场满能量，先捡到的微粒全部溢出：没有变化，但记下浪费了多少。
    full_pickup = next(e for e in escoffier['events'] if e['reason'] == '拾取元素微粒')
    assert full_pickup['change'] == 0 and full_pickup['wasted'] > 0 and full_pickup['after'] == 60


def test_simulate_reports_action_timeline(tmp_path):
    (tmp_path / 'team.json').write_text(json.dumps(TEAM), encoding='utf-8')
    (tmp_path / 'sequence.json').write_text(json.dumps(SEQUENCE), encoding='utf-8')
    (tmp_path / 'run.json').write_text(json.dumps({'team': 'team.json', 'sequence': 'sequence.json',
                                                   'log_mode': 'full'}), encoding='utf-8')
    full = simulate_battle(load_battle_config(tmp_path / 'run.json'))
    result = json.loads(web.simulate(json.dumps(TEAM), json.dumps(SEQUENCE)))['result']
    timeline = result['timeline']
    assert timeline['party'] == [10000089, 10000112] and timeline['initial_active'] == 10000089
    # 在场动作与完整日志里的 action_end 一一对应，按时间先后、互不重叠，后台动作不算。
    ends = [(e.actor, e.details['action'], e.details['start_frame'], e.frame) for e in full.logs if e.kind == 'action_end']
    actions = timeline['actions']
    assert [(a['actor'], a['action'], a['start'], a['end']) for a in actions] == ends
    assert all(a['end'] <= b['start'] for a, b in zip(actions, actions[1:]))
    assert actions[-1]['end'] <= result['duration_frames']
    assert [(s['frame'], s['from'], s['to']) for s in timeline['swaps']] == [
        (e.frame, e.details['previous'], e.actor) for e in full.logs if e.kind == 'swap']
    waits = [e for e in full.logs if e.kind in ('wait', 'swap_wait')]
    assert [(w['start'], w['frames']) for w in timeline['waits']] == [(e.frame, e.details['frames']) for e in waits]


def test_timeline_closes_the_action_a_failed_battle_stopped_in():
    sequence = {'rotations': [{'steps': [{'actor': 'furina', 'actions': ['burst', 'burst']}]}]}
    result = json.loads(web.simulate(json.dumps(TEAM), json.dumps(sequence)))['result']
    assert not result['completed']
    assert all(a['end'] is not None and a['end'] <= result['duration_frames'] for a in result['timeline']['actions'])


def test_lunar_reaction_logs_each_contributor():
    root = Path(__file__).parents[1] / 'configs' / 'battle'
    team, sequence = (root / 'linnea.team.json').read_text(), (root / 'linnea.sequence.json').read_text()
    for mode in ('expected', 'sampled'):
        result = json.loads(web.simulate(team, sequence, json.dumps({'seed': 1, 'damage_mode': mode})))['result']
        shared = [log for log in result['logs'] if log.get('contributors')]
        assert shared
        totals = {}
        for log in result['logs']:
            for c in log.get('contributors') or [{'id': log['actor'], 'amount': log['amount']}]:
                totals[c['id']] = totals.get(c['id'], 0) + c['amount']
        # 筛选某个角色时各行计入的伤害之和，等于概览里该角色的总伤害。
        assert all(abs(totals[c['id']] - c['damage']) <= 1e-6 * c['damage'] for c in result['characters'])
        for log in shared:
            people = log['contributors']
            assert abs(sum(c['amount'] for c in people) - log['amount']) <= 1e-6 * log['amount']
            assert [c['amount'] for c in people] == sorted((c['amount'] for c in people), reverse=True)
            assert all(c['own'] >= c['amount'] and c['buffs'] for c in people)
            assert [c['rank'] for c in people] == ([None] * len(people) if mode == 'expected'
                                                  else list(range(1, len(people) + 1)))


def test_brief_matches_simulate_totals():
    options = json.dumps({'seed': 2, 'damage_mode': 'expected'})
    full = json.loads(web.simulate(json.dumps(TEAM), json.dumps(SEQUENCE), options))['result']
    data = json.loads(web.brief(json.dumps(TEAM), json.dumps(SEQUENCE), options))
    assert data['ok']
    brief = data['result']
    assert brief['completed'] and brief['total_damage'] == full['total_damage'] and brief['dps'] == full['dps']
    assert brief['characters'] == {str(c['id']): c['damage'] for c in full['characters']}
    stalled = {'rotations': [{'steps': [{'actor': 'furina', 'actions': ['skill', 'skill']}]}]}
    data = json.loads(web.brief(json.dumps(TEAM), json.dumps(stalled)))
    assert data['ok'] and not data['result']['completed'] and 'cooldown' in data['result']['error']


def test_simulate_reports_errors_with_sequence_paths():
    stalled = {'rotations': [{'steps': [{'actor': 'furina', 'actions': ['skill', 'skill']}]}]}
    data = json.loads(web.simulate(json.dumps(TEAM), json.dumps(stalled)))
    assert data['ok'] and not data['result']['completed']
    assert data['result']['error_path'] == 'sequence#/rotations/0/repeat[0]/steps/0/actions/1'
    unknown = {'rotations': [{'steps': [{'actor': 'furina', 'actions': ['fly']}]}]}
    data = json.loads(web.simulate(json.dumps(TEAM), json.dumps(unknown)))
    assert not data['ok'] and 'steps/0/actions/0' in data['error']
    data = json.loads(web.simulate(json.dumps({'party': []}), json.dumps(SEQUENCE)))
    assert not data['ok'] and data['error'].startswith('party')


def test_panels_preview():
    data = json.loads(web.panels(json.dumps(TEAM)))
    assert data['ok'] and data['names']['10000089'] == '芙宁娜'
    assert data['panels']['10000089']['hp'] > 10000


def test_every_declared_action_has_a_chinese_name():
    """新增角色在适配器里声明额外动作时，要在 web_actions 里补上中文名，并标明手写还是自动。"""
    from gi_simulator.battle.hooks import load_adapter
    from gi_simulator.extensions.registry import characters
    from gi_simulator.web_actions import ACTION_NAMES, AUTO, MANUAL
    known = set(web.COMMON_ACTIONS) | set(web.OPTIONAL_ACTIONS)
    missing, stale = [], []
    for registration in characters().values():
        try:
            declared = set(load_adapter(registration).talent_categories) - known
        except (ValueError, ImportError):
            continue
        names = ACTION_NAMES.get(registration.key, {})
        missing += [f'{registration.key}.{a}' for a in sorted(declared - set(names))]
        stale += [f'{registration.key}.{a}' for a in sorted(set(names) - declared - known)]
        assert all(kind in (AUTO, MANUAL) for _, kind in names.values())
    assert not missing, missing
    assert not stale, stale
