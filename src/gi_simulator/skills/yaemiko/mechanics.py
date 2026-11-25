"""八重神子：杀生樱与位阶、天狐显真与天狐霆雷、突破天赋与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/yaemiko.json、constellations/yaemiko.json；时序按 gcsim。
本地数据为原版技能，没有 gcsim 新版的「启示」变体（杀生樱延长、超导 / 星超导强化、星超导伤害），对照时以
``revelation=0`` 关闭。单目标：杀生樱的位置、攻击范围与「距离过近摧毁已有杀生樱」不模拟。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff, StatConversion
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent
from gi_simulator.models.trace import BuffOrigin
from .definition import (CHARACTER_ID, DEFINITION, SKILL_NAME, A4_NAME, C1_NAME, C4_NAME, C6_NAME, MAX_SAKURA,
                         A4_BONUS_PER_EM, C1_ENERGY, C4_ELECTRO, C4_DURATION, C6_DEFENSE_IGNORE, SPAWN_FRAME,
                         TICK_INTERVAL)
from .models import YaeMikoState

ID = CHARACTER_ID
SOURCE = 'character:yaemiko'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack', 'plunge_collision',
                 'low_plunge', 'high_plunge')
SAKURA_KEYS = ('sakura_1', 'sakura_2', 'sakura_3', 'sakura_4')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def sakura_effect_id(slot):
    return f'yaemiko.sakura_{slot}'


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, YaeMikoState())


def sakura_level(state, member):
    """落雷位阶：存在的杀生樱数量，二命 +1（上限肆阶）。"""
    if not state.sakura:
        return 0
    return len(state.sakura) + (1 if cons_of(member) >= 2 else 0)


# ---- Buff 与命中修正 -------------------------------------------------------------------------

def collect_buffs(request, index):
    """突破四：杀生樱伤害按元素精通提升（引擎换算，不递归读取面板）。"""
    own, member = owner(request)
    if member is None or index != own or member.character.ascension < 4:
        return []
    return [_buff('a4', name=A4_NAME, damage_types=['skill'], conversions=[StatConversion(
        source='elemental_mastery', target='damage_bonus', ratio=A4_BONUS_PER_EM / 100)])]


def own_key(request, resolution):
    source = resolution.skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source.key


def apply_hit_modifiers(request, resolution, context, effects):
    """六命：杀生樱落雷无视敌人 60% 的防御力。"""
    if own_key(request, resolution) not in SAKURA_KEYS:
        return
    _, member = owner(request)
    if cons_of(member) >= 6:
        resolution.buffs.append(_buff('c6', name=C6_NAME, defense_ignore=C6_DEFENSE_IGNORE))


def after_hit(request, resolution, context, effects, health_events):
    """一命：天狐霆雷命中恢复 8 点元素能量；四命：落雷命中给全队雷元素伤害加成 5 秒。"""
    if not context.hit:
        return
    key = own_key(request, resolution)
    _, member = owner(request)
    if key == 'thunderbolt' and cons_of(member) >= 1:
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=C1_ENERGY,
                                                 reason=C1_NAME))
        record_rule('c1', True, '天狐霆雷：恢复元素能量', energy=C1_ENERGY)
    elif key in SAKURA_KEYS and cons_of(member) >= 4:
        for index in range(len(request.party)):
            effects.applied_effects.append(AppliedEffect(
                effect_id='yaemiko.c4', source_id=ID, target='member', target_index=index, duration=C4_DURATION,
                origin=origin('c4'), buff=_buff('c4', name=C4_NAME, elemental_damage_bonus={Element.ELECTRO: C4_ELECTRO})))
        record_rule('c4', True, '落雷命中：全队雷元素伤害加成')


# ---- 动作 ------------------------------------------------------------------------------------

def create_sakura(request, effects, state, member, level):
    """创造一株杀生樱：已有 3 株时摧毁最早的一株（复用其槽位，旧的持续效果被替换）。"""
    if len(state.sakura) >= MAX_SAKURA:
        slot = state.sakura.pop(0)
        record_rule('sakura_replace', True, '杀生樱已达 3 株：摧毁最早的一株')
    else:
        slot = min(set(range(MAX_SAKURA)) - set(state.sakura))
    state.sakura.append(slot)
    state.skill_level = level
    duration = DEFINITION.named_parameter('sakura_duration', level)
    # 持续效果从施放起计时（按帧战斗的锚点为动作开始），杀生樱在第 34 帧出现后再存在 14 秒。
    effects.periodic_effects.append(PeriodicEffect(
        effect_id=sakura_effect_id(slot), source_id=ID, name=SKILL_NAME, target='enemy',
        duration=duration + SPAWN_FRAME / 60, interval=TICK_INTERVAL / 60,
        action=DEFINITION.action('sakura_tick', level, 'final')))
    record_rule('sakura', True, '创造杀生樱', count=len(state.sakura))


def sakura_tick(request, effects, state, member):
    """一次落雷：按当时存在的杀生樱数量决定位阶。"""
    level = sakura_level(state, member)
    if level <= 0:
        raise ValueError('Sesshou Sakura tick without any Sakura')
    effects.damages = [DEFINITION.damage(SAKURA_KEYS[level - 1], state.skill_level, 'final')]


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(key, level, 'final')]
    elif key == 'skill':
        create_sakura(request, effects, state, member, DEFINITION.action_level(request, 'combat2'))
    elif key == 'sakura_tick':
        sakura_tick(request, effects, state, member)
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.thunderbolts = len(state.sakura)
        state.sakura = []
        effects.damages = [DEFINITION.damage('burst', level, 'final'),
                           *(DEFINITION.damage('thunderbolt', level, 'final') for _ in range(state.thunderbolts))]
        record_rule('burst', True, '摧毁杀生樱降下天狐霆雷', thunderbolts=state.thunderbolts)
    else:
        raise ValueError(f'Unsupported Yae Miko action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

def expire_yaemiko(request, slot):
    """杀生樱存在时间结束：移除该槽位的杀生樱，返回新请求。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, slot)
    return request


def expire_in_place(request, slot):
    state = request.character_states.get(ID)
    if state is not None and slot in state.sakura:
        state.sakura.remove(slot)
