"""Checks against the upstream equipment record."""
from ..validation import percentages, check_description
from .definition import VINTAGE_NAME, HP_THRESHOLD, HP_STEP, VINTAGE_DURATION, MAX_STACKS, BOOST_DURATION


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 4)
    check_description(entry, f'治疗加成提升{values[0]}；\n进行治疗时，装备者获得「{VINTAGE_NAME}」效果：生命值上限提升{values[1]}，'
                             f'且基于装备者生命值上限超过{HP_THRESHOLD}的部分，每{HP_STEP}点生命值上限都会使队伍中自己的当前场上角色的'
                             f'攻击力提升{values[2]}，通过这种方式至多提升{values[3]}。该效果持续{VINTAGE_DURATION}秒，至多叠加{MAX_STACKS}层。\n'
                             f'队伍中附近的角色触发冻结反应或星扩散反应后的{BOOST_DURATION}秒内，上述效果中生命值上限与攻击力提升的效果额外提高75%。\n'
                             '装备者处于队伍后台时，依然能触发上述效果。')
    return parsed
