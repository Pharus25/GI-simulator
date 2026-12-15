"""核对烈阳之嗣的上游被动描述与精炼数值。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = percentages(entry['values'], 2)
    check_description(
        entry,
        (
            f"重击命中敌人后，会向命中的敌人降下阳炎矢，造成攻击力{entry['values'][0]}的伤害，"
            f"并为受到阳炎矢伤害的敌人施加持续10秒的灼心效果。"
            f"装备者的重击对处于灼心状态下的敌人造成的伤害提升{entry['values'][1]}。"
            "阳炎矢每10秒至多触发一次。"
        ),
    )
    return values
