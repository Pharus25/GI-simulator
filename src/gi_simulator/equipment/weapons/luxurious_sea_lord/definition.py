"""衔珠海皇：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:luxurioussealord'
KEY = 'luxurioussealord'
IDENTITY = 12412
PASSIVE_NAME = '海洋的胜利'

# 上游 r1～r5 values（百分点）：元素爆发增伤 12%～24%，大鲔冲击攻击力倍率 100%～200%。
PARAMETER_SEMANTICS = ('burst_damage_bonus', 'damage_from_attack')

COOLDOWN = 15
DAMAGE_DELAY_FRAMES = 1
COOLDOWN_KEY = 'luxurioussealord.cooldown'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'cooldown': COOLDOWN,
    }


MECHANISMS = (
    {
        'id': 'weapon:luxurioussealord.burst_damage',
        'name': PASSIVE_NAME,
        'phase': 'collect',
        'snapshot': 'live',
        'condition': '常驻（仅对元素爆发伤害生效）',
        'effect': '元素爆发造成的伤害提升 12%/15%/18%/21%/24%',
        'implementation': 'gi_simulator.equipment.weapons.luxurious_sea_lord.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:luxurioussealord.proc',
        'name': PASSIVE_NAME,
        'phase': 'hit',
        'condition': '装备者在前台以元素爆发命中敌人，且不在 15 秒限频冷却中（本地描述未写前台限制，按 gcsim 实现）',
        'effect': '触发时锁定面板，1 帧后造成 100%/125%/150%/175%/200% 攻击力的物理范围伤害（武器技标签），并进入 15 秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.luxurious_sea_lord.mechanics:trigger_proc',
    },
    {
        'id': 'weapon:luxurioussealord.expiry',
        'name': '限频结束',
        'phase': 'expiry',
        'condition': '15 秒限频结束',
        'effect': '恢复召唤大鲔冲击的资格',
        'implementation': 'gi_simulator.equipment.weapons.luxurious_sea_lord.mechanics:expire_in_place',
    },
)
