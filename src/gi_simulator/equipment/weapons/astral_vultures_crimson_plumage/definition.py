"""星鹫赤羽：身份、参数语义与机制索引。"""
SOURCE = 'weapon:astralvulturescrimsonplumage'
KEY = 'astralvulturescrimsonplumage'
IDENTITY = 15514

# 上游 r1～r5 values（百分点）：r1 为 24% / 20%/48% / 10%/24%；后两项按队伍中异元素角色 1 名 / 至少 2 名取值。
PARAMETER_SEMANTICS = ('attack_percent', 'charged_bonus_one', 'charged_bonus_two', 'burst_bonus_one', 'burst_bonus_two')

ATTACK_DURATION = 12
SWIRL_REACTIONS = ('swirl', 'stellar_swirl')
ATTACK_KEY = 'astralvulture.attack'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:astralvulturescrimsonplumage.attack', 'name': '扩散后攻击力提高', 'phase': 'event',
     'condition': '装备者在场触发扩散或星扩散（gcsim：只计装备者自己在场时的反应）', 'effect': '十二秒内攻击力按精炼提高',
     'implementation': 'gi_simulator.equipment.weapons.astral_vultures_crimson_plumage.mechanics:activate_attack'},
    {'id': 'weapon:astralvulturescrimsonplumage.damage', 'name': '重击与元素爆发增伤', 'phase': 'hit',
     'condition': '队伍中存在至少 1 / 2 名与装备者元素类型不同的角色', 'effect': '装备者的重击与元素爆发伤害按精炼与人数提高',
     'implementation': 'gi_simulator.equipment.weapons.astral_vultures_crimson_plumage.mechanics:damage_buffs'},
    {'id': 'weapon:astralvulturescrimsonplumage.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '攻击力提高的十二秒结束', 'effect': '清除攻击力提高',
     'implementation': 'gi_simulator.equipment.weapons.astral_vultures_crimson_plumage.mechanics:expire_astral_vulture'},
)
