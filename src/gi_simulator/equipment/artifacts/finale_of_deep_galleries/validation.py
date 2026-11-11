"""Checks against the upstream equipment record."""
def validate_record(data):
    if data['effect2Pc'] != '获得15%冰元素伤害加成。' or data['effect4Pc'] != '装备者的元素能量为0时，普通攻击造成的伤害提升60%，元素爆发造成的伤害提升60%。装备者的普通攻击造成伤害后，上述元素爆发伤害提升效果将失效6秒；装备者的元素爆发造成伤害后，上述普通攻击伤害提升效果将失效6秒。角色处于队伍后台也能触发。':
        raise ValueError('Artifact description changed; review calculation rules')
