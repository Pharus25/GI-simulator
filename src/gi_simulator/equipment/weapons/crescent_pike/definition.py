"""流月针：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:crescentpike'
KEY = 'crescentpike'
IDENTITY = 13403

PASSIVE_NAME = '注能之针'
# 上游 r1～r5 values：r1 为 20（额外物理伤害倍率，百分比攻击力）。
PARAMETER_SEMANTICS = ('extra_damage_attack_percent',)

DURATION_SECONDS = 5
DURATION_FRAMES = DURATION_SECONDS * 60
DAMAGE_DELAY_FRAMES = 1
BUFF_KEY = 'crescent_pike.buff'
PROC_KEY = 'crescent_pike.proc'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.window',
        'name': PASSIVE_NAME,
        'phase': 'on_particles',
        'condition': '队伍拾取元素微粒或元素晶球时，装备者处于场上',
        'effect': '获得持续 5 秒的注能状态，重复拾取刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.crescent_pike.battle:on_particles',
    },
    {
        'id': f'{SOURCE}.proc',
        'name': PASSIVE_NAME,
        'phase': 'hit',
        'condition': '注能状态期间，装备者的普通攻击或重击命中敌人且造成大于 0 的伤害',
        'effect': '入队时锁定面板，1 帧后追加一次攻击力 20%/25%/30%/35%/40% 的物理伤害（武器技标签，无 ICD，无限频）',
        'implementation': 'gi_simulator.equipment.weapons.crescent_pike.mechanics:trigger_proc',
    },
)
