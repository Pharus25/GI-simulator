"""盈满之实：身份、参数语义与机制索引。"""
SOURCE = 'weapon:fruitoffulfillment'
KEY = 'fruitoffulfillment'
IDENTITY = 14417
PASSIVE_NAME = '圆满之相'

# 上游 r1～r5 values：每层元素精通提升（r1 为 24）。
PARAMETER_SEMANTICS = ('em_per_stack',)

ATK_LOSS_PERCENT_PER_STACK = -5.0
MAX_STACKS = 5
ICD_SECONDS = 0.3
ICD_FRAMES = 18
STACK_LOSS_SECONDS = 6
STACK_LOSS_FRAMES = STACK_LOSS_SECONDS * 60
ICD_KEY = 'fruitoffulfillment.icd'
STACK_LOSS_KEY = 'fruitoffulfillment.stack_loss'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.stacks',
        'name': PASSIVE_NAME,
        'phase': 'collect / event',
        'condition': '装备者触发任意元素反应后（后台也能触发；含超绽放/烈绽放，不含燃烧持续），'
                     '且不在 0.3 秒（18 帧）间隔内',
        'effect': '获得 1 层「盈缺」（至多 5 层）：每层元素精通 +24～36、攻击力 -5%（普通属性，非 Extra），'
                  '并刷新 6 秒（360 帧）失层计时',
        'implementation': 'gi_simulator.equipment.weapons.fruit_of_fulfillment.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '逐层消退',
        'phase': 'expiry',
        'condition': '自最后一次获得层数起每经过 6 秒（360 帧）未再获得层数',
        'effect': '失去 1 层「盈缺」，若仍有剩余层数则继续每 6 秒失去 1 层直到 0 层',
        'implementation': 'gi_simulator.equipment.weapons.fruit_of_fulfillment.mechanics:expire_fruit_of_fulfillment',
    },
)
