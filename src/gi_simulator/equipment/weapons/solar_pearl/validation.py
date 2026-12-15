"""匣里日月：校验上游精炼描述与参数。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(
        entry,
        '普通攻击命中后的6秒内，元素战技与元素爆发的伤害提高{values[0]}；'
        '元素战技与元素爆发命中后的6秒内，普通攻击的伤害提高{values[1]}。'.format(values=values),
    )
    return parsed
