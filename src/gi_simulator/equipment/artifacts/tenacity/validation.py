"""Checks against the upstream equipment record."""
def validate_record(data):
    if (data['effect2Pc'], data['effect4Pc']) != ('生命值提升20%。', '元素战技命中敌人后，使队伍中附近的所有角色攻击力提升20%，护盾强效提升30%，持续3秒。该效果每0.5秒至多触发一次。装备此圣遗物套装的角色处于队伍后台时，依然能触发该效果。'):
        raise ValueError('Artifact description changed; review calculation rules')
