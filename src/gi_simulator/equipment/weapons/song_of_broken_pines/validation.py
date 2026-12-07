"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import SONG_NAME, SIGILS_TO_TRIGGER, SIGIL_INTERVAL, SONG_DURATION, SIGIL_COOLDOWN


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 3)
    check_description(
        entry,
        f'飘游风中的「千年的大乐章」的一部分。攻击力提高{values[0]}；普通攻击或重击命中敌人时，'
        f'角色获得一枚低语之符，每{SIGIL_INTERVAL}秒内至多触发一次。拥有{SIGILS_TO_TRIGGER}枚低语之符时，'
        f'将消耗所有低语之符，使附近的队伍中所有角色获得持续{SONG_DURATION}秒的「{SONG_NAME}」效果：'
        f'普通攻击速度提高{values[1]}，攻击力提升{values[2]}。触发后{SIGIL_COOLDOWN}秒内，无法再次获得低语之符。'
        '「千年的大乐章」触发的多种数值效果中，同类数值效果不可叠加。',
    )
    return parsed
