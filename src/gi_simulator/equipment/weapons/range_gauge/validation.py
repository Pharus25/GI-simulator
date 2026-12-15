"""核对测距规的上游被动描述与精炼数值。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = percentages(entry['values'], 2)
    check_description(
        entry,
        (
            "受到治疗或进行治疗时，将赋予一枚团结标记，持续30秒，至多拥有三枚团结标记。"
            "施放元素战技或元素爆发时，将消耗所有的团结标记，产生持续10秒的「抗争」效果："
            f"每枚消耗的团结标记提高{entry['values'][0]}攻击力与{entry['values'][1]}所有元素伤害加成。"
            "每15秒至多触发一次抗争效果；角色处于队伍后台时也能获得团结标记。"
        ),
    )
    return values
