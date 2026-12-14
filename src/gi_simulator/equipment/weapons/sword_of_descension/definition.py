"""降临之剑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:swordofdescension'
KEY = 'swordofdescension'
IDENTITY = 11412
PASSIVE_NAME = '降世'

# 上游只有 r1（r2～r5 不存在，读取层按 r1 返回相同数值）：50% / 200% / 66。
# 「仅在 PlayStation® 生效」：同 gcsim 默认生效（passive=1）。
PARAMETER_SEMANTICS = ('proc_probability_percent', 'damage_from_attack', 'traveler_flat_attack')

# 只对旅行者（空、荧）生效；本项目尚未实现旅行者技能，仍按规则实现攻击力加成。
TRAVELER_IDS = frozenset({10000005, 10000007})
COOLDOWN = 10
DAMAGE_DELAY_FRAMES = 1
COOLDOWN_KEY = 'swordofdescension.cooldown'


def passive_summary(ranks):
    return dict(
        probability=ranks[0] / 100,
        damage_from_attack=ranks[1],
        traveler_flat_attack=ranks[2],
        cooldown=COOLDOWN,
    )


MECHANISMS = (
    {
        'id': 'weapon:swordofdescension.traveler_attack',
        'name': f'{PASSIVE_NAME}·旅行者',
        'phase': 'buffs',
        'condition': '旅行者（空、荧）装备（同 gcsim 默认视为 PlayStation® 平台生效）',
        'effect': '攻击力固定提升 66 点',
        'implementation': 'gi_simulator.equipment.weapons.sword_of_descension.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:swordofdescension.proc',
        'name': PASSIVE_NAME,
        'phase': 'hit',
        'condition': '装备者在前台以普通攻击或重击命中敌人、不在 10 秒冷却中，且 50% 概率判定成功'
                     '（武器设为必定触发 always_proc 时跳过概率判定；概率失败不进入冷却）',
        'effect': '1 帧后在小范围内造成 200% 攻击力的物理伤害，并进入 10 秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.sword_of_descension.mechanics:trigger_descension_proc',
    },
)
