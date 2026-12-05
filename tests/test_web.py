import json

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
    assert any(w['key'] == 'favoniussword' and w['name'] == '西风剑' for w in data['weapons'])
    assert any(s['key'] == 'goldentroupe' and s['name'] == '黄金剧团' and 4 in s['pieces'] for s in data['artifact_sets'])
    assert 'crit_rate' in data['stats']['main']['circlet'] and 'flat_hp' in data['stats']['substats']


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
