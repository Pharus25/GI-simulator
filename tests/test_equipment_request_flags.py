"""装备读取的通用请求信息：冲刺 / 替代冲刺识别与辉映·星烁状态。"""
import json
from pathlib import Path

import pytest

from gi_simulator import ActionRequest, PartyMember, Skill, SkillAction, load_character
from gi_simulator.equipment.common import is_sprint
from gi_simulator.extensions.registry import characters

SKILLS = Path(__file__).parents[1] / 'src/gi_simulator/skills'


def _request(key, action):
    registration = characters()[key]
    return ActionRequest(party=[PartyMember(character=load_character(key))],
                         action=SkillAction(character_id=registration.character_id, character_key=key, key=action,
                                            level=1))


@pytest.mark.parametrize('key,action,expected', [
    ('keqing', 'dash', True),
    ('kamisatoayaka', 'senho', True),
    ('mona', 'torrent', True),
    ('wanderer', 'windfavored_dash', True),
    ('keqing', 'senho', False),
    ('kamisatoayaka', 'skill', False),
])
def test_is_sprint(key, action, expected):
    assert is_sprint(_request(key, action)) is expected


def test_raw_skill_is_not_a_sprint():
    request = _request('keqing', 'dash').model_copy(
        update={'action': Skill(name='dash', multiplier=0, element='none')})
    assert not is_sprint(request)


def test_dash_casts_have_timings():
    declared = {key: r.dash_casts for key, r in characters().items() if r.dash_casts}
    assert set(declared) == {'kamisatoayaka', 'mona', 'chasca', 'ifa', 'mualani', 'mavuika', 'wanderer'}
    timings = {}
    for path in SKILLS.glob('*/timings.json'):
        data = json.loads(path.read_text())
        timings[data['character']] = data['actions']
    for key, casts in declared.items():
        assert set(casts) <= set(timings[key]), key
