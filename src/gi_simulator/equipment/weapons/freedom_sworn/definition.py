"""苍古自由之誓：身份、参数语义与机制索引。"""
SOURCE = 'weapon:freedomsworn'
KEY = 'freedomsworn'
IDENTITY = 11503

# 上游 r1～r5 values 的顺序（百分点）：r1 为 10% / 16% / 20%。
PARAMETER_SEMANTICS = ('damage_bonus', 'song_attack_damage_bonus', 'song_attack_percent')

SONG_NAME = '千年的大乐章·抗争之歌'
SIGILS_TO_TRIGGER = 2
SIGIL_INTERVAL = 0.5
SONG_DURATION = 12
SIGIL_COOLDOWN = 20
SONG_DAMAGE_TYPES = ('normal', 'charged', 'plunge')
# 「千年的大乐章」同类数值不叠加：攻击力与普攻类增伤各自互斥，取最强者。
MILLENNIAL_ATTACK_GROUP = 'millennial_movement.attack'
MILLENNIAL_DAMAGE_GROUP = 'millennial_movement.normal_damage'

SIGIL_ICD_KEY = 'freedom.sigil_icd'
COOLDOWN_KEY = 'freedom.cooldown'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:freedomsworn.damage',
        'name': '造成的伤害提高',
        'phase': 'collect',
        'condition': '装备即生效',
        'effect': '装备者造成的伤害按精炼提高',
        'implementation': 'gi_simulator.equipment.weapons.freedom_sworn.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:freedomsworn.sigil',
        'name': '奋起之符',
        'phase': 'event',
        'condition': '装备者触发元素反应（前后台均可），每 0.5 秒至多一次，不在二十秒冷却中',
        'effect': '获得一枚奋起之符',
        'implementation': 'gi_simulator.equipment.weapons.freedom_sworn.mechanics:gain_sigil',
    },
    {
        'id': 'weapon:freedomsworn.song',
        'name': '千年的大乐章·抗争之歌',
        'phase': 'event',
        'condition': '拥有两枚奋起之符',
        'effect': '消耗全部符，全队十二秒普攻重击下落增伤与攻击力提升（同类千年大乐章效果不叠加），二十秒内不再获得符',
        'implementation': 'gi_simulator.equipment.weapons.freedom_sworn.mechanics:gain_sigil',
    },
    {
        'id': 'weapon:freedomsworn.expiry',
        'name': '限频与冷却结束',
        'phase': 'expiry',
        'condition': '奋起之符限频或二十秒冷却结束',
        'effect': '恢复可获得奋起之符',
        'implementation': 'gi_simulator.equipment.weapons.freedom_sworn.mechanics:expire_freedom',
    },
)
