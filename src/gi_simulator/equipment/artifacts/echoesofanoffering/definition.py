"""来歆余响：身份、件数规则与机制索引。"""
SOURCE = 'artifact:echoesofanoffering'
KEY = 'echoesofanoffering'
IDENTITY = 15024

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = ("普通攻击命中敌人时，有36%概率触发「幽谷祝祀」：普通攻击造成的伤害提高，伤害提高值为攻击力的70%，该效果将在普通攻击"
              "造成伤害后的0.05秒后清除。普通攻击未触发「幽谷祝祀」时，会使下次触发概率提升20%；0.2秒内至多判定1次触发与否。")

ATTACK_BONUS = 18
BASE_CHANCE = 0.36
CHANCE_STEP = 0.2
ATTACK_RATIO = 70
WINDOW_DURATION = 0.05
INTERVAL = 0.2
EFFECT_NAME = '幽谷祝祀'

WINDOW_KEY = 'echoesofanoffering.window'
ICD_KEY = 'echoesofanoffering.icd'

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'attack_percent': ATTACK_BONUS}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {}, 'damage_types': ['normal'],
                'condition': '装备者在场时自己的普通攻击命中：0.2 秒一次判定，概率 36%（每次失败 +20%，成功后恢复）；成功时'
                             '本次及 0.05 秒内的普通攻击追加攻击力 70% 的基础伤害。显式接口逐段输入 proc 给出判定结果，按帧战斗自动抽样。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.echoesofanoffering'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '攻击力 +18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.roll', 'name': '幽谷祝祀判定', 'phase': 'hit',
     'condition': '至少装备4件，装备者在场时自己的普通攻击命中，不在幽谷祝祀 0.05 秒内且 0.2 秒判定间隔就绪',
     'effect': '按当前概率判定：成功则本次命中追加伤害并开启 0.05 秒窗口，概率恢复 36%；失败则概率 +20%；两种结果都开始 0.2 秒间隔',
     'implementation': f'{_IMPL}.mechanics:echoes_hit'},
    {'id': f'{SOURCE}.damage', 'name': '幽谷祝祀追加伤害', 'phase': 'hit',
     'condition': '判定成功的这次命中，以及 0.05 秒窗口内装备者的其他普通攻击命中（不再判定）',
     'effect': '追加攻击力 70% 的基础伤害（按命中时的攻击力，gcsim 同）', 'implementation': f'{_IMPL}.mechanics:echoes_hit'},
)
