"""无垠蔚蓝之歌：校验上游精炼描述与参数。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(
        entry,
        (
            '普通攻击或重击命中敌人后的6秒内，普通攻击造成的伤害提升{values[0]}，'
            '重击造成的伤害提升{values[1]}。该效果至多叠加3次，每0.3秒至多触发一次。'
        ).format(values=values),
    )
    return parsed
