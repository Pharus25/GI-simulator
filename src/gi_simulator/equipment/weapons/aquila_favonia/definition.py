"""风鹰剑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:aquilafavonia'
KEY = 'aquilafavonia'
IDENTITY = 11501
PASSIVE_NAME = '西风之鹰的抗争'

# 上游 r1～r5 values（百分点）：r1 为 20% / 100% / 200%（攻击力、按攻击力的治疗、按攻击力的伤害）。
PARAMETER_SEMANTICS = ('attack_percent', 'healing_from_attack', 'damage_from_attack')

COOLDOWN = 15
# gcsim（OnPlayerHPDrain 且为外部伤害、扣除护盾后仍有扣血、受击者为装备者）：触发时锁定装备者面板，
# 立即按攻击力治疗当前场上角色（装备者治疗加成生效），1 帧后对敌人造成物理伤害。
DAMAGE_DELAY_FRAMES = 1
COOLDOWN_KEY = 'aquila.cooldown'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:aquilafavonia.attack', 'name': PASSIVE_NAME, 'phase': 'buffs',
     'condition': '常驻', 'effect': '攻击力按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.aquila_favonia.mechanics:collect_passive_buffs'},
    {'id': 'weapon:aquilafavonia.trigger', 'name': f'{PASSIVE_NAME}·苏醒', 'phase': 'health',
     'condition': '装备者受到伤害（动作带 incoming_damage，扣除护盾后仍扣血），不在 15 秒冷却中',
     'effect': '进入 15 秒冷却；按帧战斗中立即按装备者攻击力治疗当前场上角色，1 帧后造成攻击力比例的物理伤害（gcsim 同）',
     'implementation': 'gi_simulator.equipment.weapons.aquila_favonia.mechanics:observe_damage_taken'},
    {'id': 'weapon:aquilafavonia.effects', 'name': f'{PASSIVE_NAME}·治疗与伤害', 'phase': 'battle',
     'condition': '按帧战斗中触发苏醒', 'effect': '治疗与伤害按触发时锁定的装备者面板结算',
     'implementation': 'gi_simulator.equipment.weapons.aquila_favonia.battle:state_event'},
    {'id': 'weapon:aquilafavonia.expiry', 'name': '冷却结束', 'phase': 'expiry',
     'condition': '15 秒结束', 'effect': '可再次触发',
     'implementation': 'gi_simulator.equipment.weapons.aquila_favonia.mechanics:expire_aquila'},
)
