"""暗巷的酒与诗：校验上游精炼描述与参数。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(
        entry,
        '普通攻击命中敌人后，冲刺或替代冲刺的能力消耗的体力降低{values[0]}，持续5秒。'
        '此外，使用冲刺或替代冲刺的能力后，攻击力提升{values[1]}，持续5秒。'.format(values=values),
    )
    return parsed
