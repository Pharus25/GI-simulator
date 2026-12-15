"""核对静谧之曲的上游被动描述与精炼数值。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = percentages(entry['values'], 1)
    check_description(
        entry,
        f"受到治疗后，造成的伤害提升{entry['values'][0]}，持续8秒。角色处于队伍后台也能触发。",
    )
    return values
