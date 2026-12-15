"""乘浪的回旋：校验上游精炼描述与参数。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 3)
    check_description(
        entry,
        (
            '游泳消耗的体力降低15%。此外，施放元素战技后的10秒内，生命值上限提升{values[0]}，'
            '队伍中每存在一位水元素类型的角色，生命值上限将进一步提升{values[1]}，'
            '至多通过这种方式提升{values[2]}，该效果每15秒至多触发一次。'
        ).format(values=values),
    )
    return parsed
