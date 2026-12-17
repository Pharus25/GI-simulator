"""图莱杜拉的回忆：身份、参数语义与机制索引。"""
SOURCE = 'weapon:tulaytullahsremembrance'
KEY = 'tulaytullahsremembrance'
IDENTITY = 14512
PASSIVE_NAME = '堙没的蓝宝石泪滴'
MAX_STACKS = 10
WINDOW_DURATION = 14
TICK_INTERVAL_SECONDS = 1
HIT_STACKS = 2
# gcsim internal/weapons/catalyst/tulaytullahsremembrance/tulaytullahsremembrance.go:95,98：AddStatus 0.3 秒，StatusIsActive 判断。
HIT_ICD_FRAMES = 18
WINDOW_KEY = f'{KEY}.window'
ICD_KEY = f'{KEY}.icd'

# 上游 r1～r5 values（百分点）：普攻速度、每秒普攻增伤、普攻命中增伤、最大普攻增伤（r1 为 10% / 4.8% / 9.6% / 48%）。
PARAMETER_SEMANTICS = ('normal_attack_speed', 'normal_damage_per_second', 'normal_damage_per_hit', 'max_normal_damage')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MECHANICS = 'gi_simulator.equipment.weapons.tulaytullahs_remembrance.mechanics'
_BATTLE = 'gi_simulator.equipment.weapons.tulaytullahs_remembrance.battle'
MECHANISMS = (
    {
        'id': f'{SOURCE}.attack_speed',
        'name': f'{PASSIVE_NAME}·普通攻击速度',
        'phase': 'battle',
        'condition': '按帧战斗中装备者在上一段普通攻击动画内开始下一段普通攻击或重击（gcsim 的普通攻击状态，首段不加速）',
        'effect': '普通攻击速度按精炼提升 10%～20%（流浪者等重击按攻速缩放的角色，接在普攻之后的重击同样加速）',
        'implementation': f'{_BATTLE}:attack_speed',
    },
    {
        'id': f'{SOURCE}.normal_damage',
        'name': f'{PASSIVE_NAME}·普通攻击增伤',
        'phase': 'buffs',
        'condition': '施放元素战技后 14 秒内且处于场上，按层数实时生效（至多 10 层）',
        'effect': '每层提供按精炼提升的普通攻击伤害加成（4.8%～9.6%/层，上限 48%～96%）',
        'implementation': f'{_MECHANICS}:collect_passive_buffs',
        'snapshot': 'live',
    },
    {
        'id': f'{SOURCE}.skill',
        'name': f'{PASSIVE_NAME}·施放战技重置并开启',
        'phase': 'cast',
        'condition': '装备者在场施放元素战技',
        'effect': '先清除原有层数，再开启 14 秒窗口并每秒叠加 1 层',
        'implementation': f'{_MECHANICS}:activate_on_skill',
    },
    {
        'id': f'{SOURCE}.hit',
        'name': f'{PASSIVE_NAME}·普攻命中叠层',
        'phase': 'hit',
        'condition': '窗口期间普通攻击命中敌人，每 0.3 秒至多一次',
        'effect': '叠加 2 层（相当于 9.6%～19.2% 普攻增伤），上限 10 层',
        'implementation': f'{_MECHANICS}:gain_on_normal_hit',
    },
    {
        'id': f'{SOURCE}.switch',
        'name': f'{PASSIVE_NAME}·退场清空',
        'phase': 'switch',
        'condition': '装备者退场',
        'effect': '移除窗口并清除层数',
        'implementation': f'{_MECHANICS}:clear_on_leave',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '14 秒窗口或 0.3 秒普攻叠层间隔结束',
        'effect': '移除窗口与层数，或恢复普攻叠层资格',
        'implementation': f'{_MECHANICS}:expire_tulaytullahs_remembrance',
    },
)
