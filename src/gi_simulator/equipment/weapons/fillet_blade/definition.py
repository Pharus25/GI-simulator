"""吃虎鱼刀：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:filletblade'
KEY = 'filletblade'
IDENTITY = 11305
PASSIVE_NAME = '决'

# 上游 r1～r5 values：伤害倍率 240%～400% 攻击力，冷却 15～11 秒。
PARAMETER_SEMANTICS = ('damage_from_attack', 'cooldown_seconds')
PROBABILITY_PERCENT = 50
DAMAGE_DELAY_FRAMES = 1
COOLDOWN_KEY = 'filletblade.cooldown'
PROC_EVENT_KEY = 'filletblade.proc'
REROLL_KEY = 'filletblade.reroll'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'probability': PROBABILITY_PERCENT / 100,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.proc',
        'name': PASSIVE_NAME,
        'phase': 'on_hit / on_reaction_damage',
        'condition': '装备者在场时攻击命中敌人（含反应伤害，伤害为 0 不触发）、不在冷却中，且 50% 概率判定成功'
                     '（武器设为必定触发 always_proc 时跳过概率判定；概率失败不进入冷却）',
        'effect': '触发当帧锁面板，1 帧后对被命中敌人造成 240%/280%/320%/360%/400% 攻击力的物理伤害，并进入 15/14/13/12/11 秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.fillet_blade.mechanics:trigger_proc',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}冷却结束',
        'phase': 'expiry',
        'condition': '15/14/13/12/11 秒冷却结束',
        'effect': '冷却就绪，可再次触发',
        'implementation': 'gi_simulator.equipment.weapons.fillet_blade.mechanics:expire_in_place',
    },
)
