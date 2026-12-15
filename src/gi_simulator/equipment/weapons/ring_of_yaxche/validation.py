"""木棉之环：校验上游精炼描述与参数。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(
        entry,
        (
            '施放元素战技时，获得「玉锻之冕」效果：每1000点生命值上限都会使普通攻击造成的伤害提升{values[0]}，'
            '持续10秒。通过这种方式至多使普通攻击造成的伤害提升{values[1]}。'
        ).format(values=values),
    )
    return parsed
