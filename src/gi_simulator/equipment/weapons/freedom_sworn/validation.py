"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import SONG_NAME, SIGIL_INTERVAL, SONG_DURATION, SIGIL_COOLDOWN


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 3)
    check_description(entry, f'飘游风中的「千年的大乐章」的一部分。造成的伤害提高{values[0]}；触发元素反应时，角色获得一枚奋起之符，'
                             f'每{SIGIL_INTERVAL:g}秒内至多触发一次，角色处于队伍后台也能触发。拥有2枚奋起之符时，将消耗所有奋起之符，'
                             f'使附近的队伍中所有角色获得持续{SONG_DURATION}秒的「{SONG_NAME}」效果：普通攻击、重击、下落攻击造成的伤害提高'
                             f'{values[1]}，攻击力提升{values[2]}。触发后{SIGIL_COOLDOWN}秒内，无法再次获得奋起之符。'
                             '「千年的大乐章」触发的多种数值效果中，同类数值效果不可叠加。')
    return parsed
