"""群王局戏：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:clashofkings'
KEY = 'clashofkings'
IDENTITY = 14435
PASSIVE_NAME = '被遗忘的昼夜'
BUFF_NAME = '棋中法度'

BUFF_SECONDS = 6
BUFF_FRAMES = BUFF_SECONDS * 60
EXTEND_SECONDS = 6
EXTEND_FRAMES = EXTEND_SECONDS * 60
ICD_SECONDS = 12
ICD_FRAMES = ICD_SECONDS * 60
EXT_SECONDS = 12
EXT_FRAMES = EXT_SECONDS * 60

BUFF_KEY = 'clashofkings.buff'
ICD_KEY = 'clashofkings.icd'
EXT_KEY = 'clashofkings.extension'

# 上游 r1～r5 values 的顺序：攻击力% / 元素精通提升
PARAMETER_SEMANTICS = ('attack_percent', 'elemental_mastery')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.buff',
        'name': BUFF_NAME,
        'phase': 'cast / collect_buffs',
        'condition': '装备者在场施放元素战技（每 12 秒至多触发一次）',
        'effect': '获得 6 秒「棋中法度」（攻击力与元素精通提升）及 12 秒「可延长」标记',
        'implementation': 'gi_simulator.equipment.weapons.clash_of_kings.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.extend',
        'name': f'{BUFF_NAME}·延长',
        'phase': 'hit',
        'condition': '「棋中法度」与「可延长」标记生效期间，装备者在场重击命中敌人',
        'effect': '移除「可延长」标记，使「棋中法度」剩余持续时间延长 6 秒（至多一次）',
        'implementation': 'gi_simulator.equipment.weapons.clash_of_kings.mechanics:on_charged_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '「棋中法度」、12 秒冷却或 12 秒「可延长」标记结束',
        'effect': '移除「棋中法度」或「可延长」标记，或结束触发冷却',
        'implementation': 'gi_simulator.equipment.weapons.clash_of_kings.mechanics:expire_clash_of_kings',
    },
)
