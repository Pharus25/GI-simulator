"""乌髓孑灯：校验上游精炼描述与参数。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 3)
    check_description(
        entry,
        (
            '绽放反应造成的伤害提升{values[0]}，月绽放反应伤害提升{values[1]}。'
            '月兆·满辉：月绽放反应伤害额外提升{values[2]}。'
        ).format(values=values),
    )
    return parsed
