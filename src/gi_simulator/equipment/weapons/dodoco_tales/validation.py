"""嘟嘟可故事集：校验上游精炼描述与参数。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(
        entry,
        '普通攻击命中敌人后的6秒内，重击造成的伤害提升{values[0]}；'
        '重击命中敌人后的6秒内，攻击力提升{values[1]}。'.format(values=values),
    )
    return parsed
