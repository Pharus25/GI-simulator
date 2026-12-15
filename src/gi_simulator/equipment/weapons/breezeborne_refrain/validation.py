"""柔风游弦：校验上游精炼描述与参数。"""
from ..validation import check_description, percentages


def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(
        entry,
        '元素充能效率提升{values[0]}。装备者的元素战技或元素爆发命中敌人时，获得一层「纯净者的圣咏」，'
        '该效果至多叠加3层，每0.03秒至多获得一层。叠加至3层时，将清除所有「纯净者的圣咏」，'
        '获得「蛇信的死毒」：使队伍中附近的所有角色造成的星烁反应伤害提升{values[1]}，持续12秒，'
        '期间无法再次获得「纯净者的圣咏」。装备者处于队伍后台时，依然能触发上述效果。'.format(values=values),
    )
    return parsed
