"""万国诸海图谱：校验上游精炼描述与参数。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 1)
    check_description(
        entry,
        '触发元素反应后的10秒内，获得{values[0]}元素伤害加成，该效果最多可以叠加2层。'.format(values=values),
    )
    return parsed
