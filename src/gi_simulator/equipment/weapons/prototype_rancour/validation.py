"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# 试作斩岩 r1 描述：普通攻击或重击命中时，攻击力和防御力提高4%，持续6秒，最多叠加4层。该效果每0.3秒只能触发一次。
# 白影剑 r1 描述：普通攻击和重击命中后，攻击力和防御力提高6%。该效果持续6秒，最多叠加4层，每0.5秒只能触发一次。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def _validate_with_template(entry, template):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 1:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, template.format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0


def validate_passive(entry, rank):
    return _validate_with_template(
        entry,
        "普通攻击或重击命中时，攻击力和防御力提高{values[0]}，持续6秒，最多叠加4层。该效果每0.3秒只能触发一次。",
    )


def validate_whiteblind_passive(entry, rank):
    return _validate_with_template(
        entry,
        "普通攻击和重击命中后，攻击力和防御力提高{values[0]}。该效果持续6秒，最多叠加4层，每0.5秒只能触发一次。",
    )
