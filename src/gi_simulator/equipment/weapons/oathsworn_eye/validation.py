"""证誓之明瞳：校验上游精炼描述与参数。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 1)
    check_description(
        entry,
        '施放元素战技后，元素充能效率提升{values[0]}，持续10秒。'.format(values=values),
    )
    return parsed
