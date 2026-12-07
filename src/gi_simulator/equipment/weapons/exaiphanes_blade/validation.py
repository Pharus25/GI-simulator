"""Checks against the upstream equipment record; r1 uses a different description and value layout."""
import re
from ..validation import check_description
from .definition import RESONANCE_CRIT_DAMAGE, BUFF_DURATION, COOLDOWN

PERCENT = re.compile(r'(\d+(?:\.\d+)?)%')
NUMBER = re.compile(r'\d+')
TAIL = f'该效果每{COOLDOWN}秒至多触发一次，角色处于队伍后台也能触发。'


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) not in (2, 4):
        raise ValueError('Weapon refinement parameters changed')
    if len(values) == 4:
        attack, duration, energy, cooldown = values
        if not (PERCENT.fullmatch(attack) and duration == str(BUFF_DURATION) and NUMBER.fullmatch(energy)
                and cooldown == str(COOLDOWN)):
            raise ValueError('Weapon refinement parameters changed')
        check_description(entry, f'旅行者装备时，命中敌人后，攻击力提升{attack}，持续{BUFF_DURATION}秒，'
                                 f'并使旅行者恢复{energy}点元素能量。{TAIL}')
    else:
        attack, energy = values
        if not (PERCENT.fullmatch(attack) and NUMBER.fullmatch(energy)):
            raise ValueError('Weapon refinement parameters changed')
        check_description(entry, f'旅行者装备时，每与一种元素共鸣过，旅行者的暴击伤害就会提升{RESONANCE_CRIT_DAMAGE}%。'
                                 f'此外，旅行者的攻击命中敌人后，攻击力提升{attack}，持续{BUFF_DURATION}秒，'
                                 f'并使旅行者恢复{energy}点元素能量。{TAIL}')
    return [float(attack[:-1]), float(energy)]
