"""松籁响起之时：身份、参数语义与机制索引。"""
SOURCE = 'weapon:songofbrokenpines'
KEY = 'songofbrokenpines'
IDENTITY = 12503

# 上游 r1～r5 values（百分点）：r1 为 16% / 12% / 20%。
PARAMETER_SEMANTICS = ('attack_percent', 'song_normal_attack_speed', 'song_attack_percent')

SONG_NAME = '千年的大乐章·揭旗之歌'
SIGILS_TO_TRIGGER = 4
SIGIL_INTERVAL = 0.3
SONG_DURATION = 12
SIGIL_COOLDOWN = 20
SIGIL_DAMAGE_TYPES = ('normal', 'charged')
# 「千年的大乐章」同类数值不叠加：攻击力与苍古自由之誓共用互斥组。
MILLENNIAL_ATTACK_GROUP = 'millennial_movement.attack'

SIGIL_ICD_KEY = 'songofbrokenpines.sigil_icd'
COOLDOWN_KEY = 'songofbrokenpines.cooldown'
SONG_WINDOW_KEY = 'songofbrokenpines.song'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:songofbrokenpines.attack',
        'name': '攻击力提高',
        'phase': 'collect',
        'condition': '装备即生效',
        'effect': '装备者的攻击力按精炼提升',
        'implementation': 'gi_simulator.equipment.weapons.song_of_broken_pines.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:songofbrokenpines.sigil',
        'name': '低语之符',
        'phase': 'hit',
        'condition': '装备者在场时普通攻击或重击命中敌人，每 0.3 秒至多一次，不在二十秒冷却中',
        'effect': '获得一枚低语之符',
        'implementation': 'gi_simulator.equipment.weapons.song_of_broken_pines.mechanics:gain_sigil',
    },
    {
        'id': 'weapon:songofbrokenpines.song',
        'name': SONG_NAME,
        'phase': 'hit',
        'condition': '拥有四枚低语之符',
        'effect': '消耗全部符，全队十二秒普通攻击速度与攻击力提升（同类千年大乐章攻击力效果不叠加），二十秒内不再获得符',
        'implementation': 'gi_simulator.equipment.weapons.song_of_broken_pines.mechanics:gain_sigil',
    },
    {
        'id': 'weapon:songofbrokenpines.attack_speed',
        'name': f'{SONG_NAME}·攻速',
        'phase': 'battle',
        'condition': '按帧战斗中，揭旗之歌持续期间当前场上角色在上一段普通攻击动画内开始下一段普通攻击'
                     '（gcsim 的普通攻击状态，首段不加速）',
        'effect': '缩短普通攻击的衔接帧',
        'implementation': 'gi_simulator.equipment.weapons.song_of_broken_pines.battle:party_attack_speed',
    },
    {
        'id': 'weapon:songofbrokenpines.expiry',
        'name': '限频、持续时间与冷却结束',
        'phase': 'expiry',
        'condition': '低语之符限频、十二秒揭旗之歌或二十秒冷却结束',
        'effect': '恢复可获得低语之符或结束攻速增益',
        'implementation': 'gi_simulator.equipment.weapons.song_of_broken_pines.mechanics:expire_pines',
    },
)
