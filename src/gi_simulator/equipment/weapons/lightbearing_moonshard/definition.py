"""朏魄含光：身份、参数语义与机制索引。"""
SOURCE = 'weapon:lightbearingmoonshard'
KEY = 'lightbearingmoonshard'
IDENTITY = 11519

# 上游 r1～r5 values 的顺序：r1 为 20%（防御力，百分点）/ 64%（月结晶反应伤害，百分点）。
PARAMETER_SEMANTICS = ('defense_percent', 'lunar_crystallize_bonus')

SKILL_WINDOW = 5


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:lightbearingmoonshard.defense', 'name': '防御力提升', 'phase': 'collect',
     'condition': '装备时', 'effect': '防御力按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.lightbearing_moonshard.mechanics:collect_passive_buffs'},
    {'id': 'weapon:lightbearingmoonshard.skill', 'name': '战技后月结晶增伤', 'phase': 'on_cast / prepare_reaction_damage',
     'condition': '装备者在场施放元素战技后 5 秒内（gcsim：施放时装备者须为当前场上角色）',
     'effect': '装备者参与的月结晶反应伤害（含直接月结晶）按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.lightbearing_moonshard.mechanics:lunar_modifiers'},
    {'id': 'weapon:lightbearingmoonshard.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '战技后 5 秒窗口结束', 'effect': '移除月结晶增伤',
     'implementation': 'gi_simulator.equipment.weapons.lightbearing_moonshard.mechanics:expire_moonshard'},
)
