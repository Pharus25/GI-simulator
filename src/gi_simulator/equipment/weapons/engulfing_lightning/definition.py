"""薙草之稻光：身份、参数语义与机制索引。"""
SOURCE = 'weapon:engulfinglightning'
KEY = 'engulfinglightning'
IDENTITY = 13509

# 上游 r1～r5 values：r1 为 28%（攻击力 / 超出的充能，百分点）/ 80%（攻击力上限）/ 30%（爆发后充能）。
PARAMETER_SEMANTICS = ('attack_per_energy_recharge', 'attack_cap', 'burst_energy_recharge')
BURST_DURATION = 12


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:engulfinglightning.attack', 'name': '攻击力换算', 'phase': 'collect',
     'condition': '装备即生效', 'effect': '攻击力提升元素充能效率超出 100% 部分的若干比例（有上限；换算，不递归）',
     'implementation': 'gi_simulator.equipment.weapons.engulfing_lightning.mechanics:collect_passive_buffs'},
    {'id': 'weapon:engulfinglightning.burst', 'name': '爆发后充能', 'phase': 'on_cast / collect',
     'condition': '施放元素爆发后 12 秒内', 'effect': '元素充能效率提升',
     'implementation': 'gi_simulator.equipment.weapons.engulfing_lightning.mechanics:open_window'},
    {'id': 'weapon:engulfinglightning.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '爆发后 12 秒结束', 'effect': '移除充能提升',
     'implementation': 'gi_simulator.equipment.weapons.engulfing_lightning.mechanics:expire_in_place'},
)
