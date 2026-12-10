"""八重神子：杀生樱与位阶、天狐显真与天狐霆雷、突破天赋与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/yaemiko.json、constellations/yaemiko.json；时序按 gcsim。
本地数据为原版技能；「启示」变体（杀生樱延长、超导 / 星超导强化落雷、星超导伤害与突破一、命座的改动）本地数据未收录，
数值与时序取自 gcsim，成员以 ``PartyMember.revelation`` 开启（gcsim ``revelation=1``），默认按原版。显式接口不推进
时钟：强化资格与限频由 ``on_event`` / 到期函数维护，突破一的额外落雷只在按帧战斗中由适配器安排。
单目标：杀生樱的位置、攻击范围与「距离过近摧毁已有杀生樱」不模拟。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction, PeriodicEffect
from gi_simulator.models.buffs import Buff, StatConversion
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from gi_simulator.engine.member_stats import resolve_member_stats
from .definition import (CHARACTER_ID, DEFINITION, SKILL_NAME, A4_NAME, C1_NAME, C2_NAME, C4_NAME, C6_NAME, MAX_SAKURA,
                         A4_BONUS_PER_EM, C1_ENERGY, C4_ELECTRO, C4_DURATION, C6_DEFENSE_IGNORE, SPAWN_FRAME,
                         TICK_INTERVAL, REVELATION_NAME, REVELATION_SAKURA_EXTENSION, REVELATION_CHARGE_DURATION,
                         REVELATION_INTERVAL, REVELATION_FLAT_ATTACK, C1_REV_ELECTRO, C1_REV_STELLAR,
                         C1_REV_DURATION, C2_REV_MASTERY, C4_REV_BURST, C4_REV_ENERGY, C4_REV_INTERVAL,
                         C6_REV_CRIT_DAMAGE)
from .models import YaeMikoInputs, YaeMikoState

ID = CHARACTER_ID
SOURCE = 'character:yaemiko'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack', 'plunge_collision',
                 'low_plunge', 'high_plunge')
SAKURA_KEYS = ('sakura_1', 'sakura_2', 'sakura_3', 'sakura_4')
TRIGGER_REACTIONS = frozenset({Reaction.SUPERCONDUCT, Reaction.STELLAR_CONDUCT})
EXPIRY_KEYS = ('charged', 'revelation_icd', 'c4_icd')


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


def revealed(member):
    """该成员使用启示版技能。"""
    return member is not None and member.revelation


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'yaemiko.{key}', operation=operation, duration=duration))


def stellar_skill(key, level=None):
    return DEFINITION.damage(key, level, 'final').model_copy(update={'reaction_damage': Reaction.STELLAR_CONDUCT})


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
    """突破四：杀生樱伤害按元素精通提升（引擎换算，不递归读取面板）；启示版二、四、六命。只读。"""
    own, member = owner(request)
    if member is None:
        return []
    result = []
    if index == own and member.character.ascension >= 4:
        result.append(_buff('a4', name=A4_NAME, damage_types=['skill'], conversions=[StatConversion(
            source='elemental_mastery', target='damage_bonus', ratio=A4_BONUS_PER_EM / 100)]))
    if not revealed(member):
        return result
    cons = cons_of(member)
    state = request.character_states.get(ID)
    level = sakura_level(state, member) if state is not None else 0
    if cons >= 2 and level and index in (own, request.active_index):
        result.append(_buff('c2_revelation', name=f'{C2_NAME}·{REVELATION_NAME}',
                            elemental_mastery=C2_REV_MASTERY[level]))
    if index == own and cons >= 4:
        result.append(_buff('c4_revelation', name=f'{C4_NAME}·{REVELATION_NAME}', damage_types=['burst'],
                            damage_bonus=C4_REV_BURST))
    if index == own and cons >= 6:
        result.append(_buff('c6_revelation', name=f'{C6_NAME}·{REVELATION_NAME}', reaction_modifiers=[ReactionModifier(
            name=f'{C6_NAME}·{REVELATION_NAME}', reactions={Reaction.STELLAR_CONDUCT}, origins={'direct'},
            crit_damage=C6_REV_CRIT_DAMAGE)]))
    return result


def own_key(request, resolution):
    source = resolution.skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source.key


def apply_hit_modifiers(request, resolution, context, effects):
    """六命：杀生樱落雷无视敌人 60% 的防御力；启示版强化落雷附加八重神子攻击力 80% 的基础伤害。"""
    if own_key(request, resolution) not in SAKURA_KEYS:
        return
    own, member = owner(request)
    if cons_of(member) >= 6:
        resolution.buffs.append(_buff('c6', name=C6_NAME, defense_ignore=C6_DEFENSE_IGNORE))
    state = request.character_states.get(ID)
    if revealed(member) and state is not None and state.enhanced:
        addition = REVELATION_FLAT_ATTACK / 100 * resolve_member_stats(request, own)['attack']
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(BuffUsage(
            name=f'{REVELATION_NAME}·杀生樱强化', origin=origin('revelation'), recipient_id=ID,
            values={'additive_base_damage': addition}, category='modifier'))


def grant_c1(request, effects, reason):
    """启示版一命：全队雷元素伤害加成与星超导伤害（直接）提升 10 秒，再次触发刷新。"""
    _, member = owner(request)
    if not revealed(member) or cons_of(member) < 1:
        return
    name = f'{C1_NAME}·{REVELATION_NAME}'
    for index in range(len(request.party)):
        effects.applied_effects.append(AppliedEffect(
            effect_id='yaemiko.c1_revelation', source_id=ID, target='member', target_index=index,
            duration=C1_REV_DURATION, origin=origin('c1_revelation'), buff=_buff(
                'c1_revelation', name=name, elemental_damage_bonus={Element.ELECTRO: C1_REV_ELECTRO},
                reaction_modifiers=[ReactionModifier(name=name, reactions={Reaction.STELLAR_CONDUCT},
                                                     origins={'direct'}, damage_bonus=C1_REV_STELLAR)])))
    record_rule('c1_revelation', True, f'{reason}：全队雷元素伤害与星超导伤害提升')


def on_event(request, event, effects):
    """启示版：队伍中的角色触发超导或星超导，获得 8 秒强化资格（刷新）；由八重神子触发时另给予一命效果。"""
    if not isinstance(event, ReactionEvent) or event.reaction not in TRIGGER_REACTIONS:
        return
    _, member = owner(request)
    state = request.character_states.get(ID)
    if not revealed(member) or state is None:
        return
    state.charged = True
    state_event(effects, 'charged', 'refresh', REVELATION_CHARGE_DURATION)
    record_rule('revelation', True, '队伍触发超导 / 星超导：下一道落雷强化', reaction=event.reaction.value)
    if event.source_id == ID:
        grant_c1(request, effects, '八重神子触发超导 / 星超导')


def on_reaction_damage(request, event, effects):
    """启示版一命：八重神子造成星超导伤害（直接，gcsim AttackTagDirectStellarConduct）时给予一命效果。"""
    breakdown = event.result.breakdown
    if event.source_id == ID and breakdown.reaction == Reaction.STELLAR_CONDUCT and breakdown.origin == 'direct':
        grant_c1(request, effects, '八重神子造成星超导伤害')


def after_hit(request, resolution, context, effects, health_events):
    """一命：天狐霆雷命中恢复 8 点元素能量；四命：落雷命中给全队雷元素伤害加成 5 秒（启示版另回能）；
    启示版：强化落雷命中时处于辉映·星超导则追加星超导伤害。"""
    if not context.hit:
        return
    key = own_key(request, resolution)
    _, member = owner(request)
    state = request.character_states.get(ID)
    if key in SAKURA_KEYS and state is not None and state.enhanced:
        state.enhanced = False
        if state.radiance == 'stellar_conduct':
            effects.followups.append(FollowupAction(
                source_id=ID, reason=f'{REVELATION_NAME}·星超导落雷', phase='after_hit',
                skill=stellar_skill('revelation_stellar')))
            record_rule('revelation_stellar', True, '辉映·星超导：强化落雷追加星超导伤害')
    if key in SAKURA_KEYS and revealed(member) and cons_of(member) >= 4 and state is not None:
        if state.c4_ready:
            state.c4_ready = False
            state_event(effects, 'c4_icd', 'refresh', C4_REV_INTERVAL)
            effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                                     amount=C4_REV_ENERGY, reason=f'{C4_NAME}·{REVELATION_NAME}'))
            record_rule('c4_revelation', True, '落雷命中：恢复元素能量', energy=C4_REV_ENERGY)
        else:
            record_rule('c4_revelation', False, '四命回能限频中')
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

def spawn_sakura(state):
    """最早一株待出现的杀生樱出现；已有 3 株时摧毁最早的一株，返回被摧毁的槽位（没有时为 None）。"""
    slot = state.pending.pop(0)
    removed = state.sakura.pop(0) if len(state.sakura) >= MAX_SAKURA else None
    state.sakura.append(slot)
    if removed is not None:
        record_rule('sakura_replace', True, '杀生樱已达 3 株：摧毁最早的一株')
    record_rule('sakura', True, '杀生樱出现', count=len(state.sakura))
    return removed


def create_sakura(request, effects, state, member, level):
    """创造一株杀生樱。显式接口立即出现：已有 3 株时摧毁最早的一株（复用其槽位，旧的持续效果被替换）；按帧战斗
    记入 ``pending``，由适配器在第 34 帧使其出现（届时才摧毁多出的一株）。"""
    inputs = request.character_inputs.get(ID) or YaeMikoInputs()
    free = min(set(range(2 * MAX_SAKURA)) - set(state.sakura) - set(state.pending))
    if inputs.defer:
        slot = free
        state.pending.append(slot)
    else:
        slot = state.sakura.pop(0) if len(state.sakura) >= MAX_SAKURA else free
        if slot != free:
            record_rule('sakura_replace', True, '杀生樱已达 3 株：摧毁最早的一株')
        state.sakura.append(slot)
        record_rule('sakura', True, '杀生樱出现', count=len(state.sakura))
    state.skill_level = level
    duration = DEFINITION.named_parameter('sakura_duration', level)
    if revealed(member):
        duration += REVELATION_SAKURA_EXTENSION
    # 持续效果从施放起计时（按帧战斗的锚点为动作开始），杀生樱在第 34 帧出现后再存在 14 秒。
    effects.periodic_effects.append(PeriodicEffect(
        effect_id=sakura_effect_id(slot), source_id=ID, name=SKILL_NAME, target='enemy',
        duration=duration + SPAWN_FRAME / 60, interval=TICK_INTERVAL / 60,
        action=DEFINITION.action('sakura_tick', level, 'final')))


def sakura_tick(request, effects, state, member):
    """一次落雷：按当时存在的杀生樱数量决定位阶。"""
    level = sakura_level(state, member)
    if level <= 0:
        raise ValueError('Sesshou Sakura tick without any Sakura')
    effects.damages = [DEFINITION.damage(SAKURA_KEYS[level - 1], state.skill_level, 'final')]
    if revealed(member) and state.charged and state.revelation_ready:
        state.charged = state.revelation_ready = False
        state.enhanced = True
        state_event(effects, 'charged', 'clear')
        state_event(effects, 'revelation_icd', 'refresh', REVELATION_INTERVAL)
        record_rule('revelation', True, '消耗强化资格：本次落雷强化')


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
        effects.damages = [DEFINITION.damage('burst', level, 'final'),
                           *(DEFINITION.damage('thunderbolt', level, 'final') for _ in range(state.thunderbolts))]
        if revealed(member):
            record_rule('revelation_burst', True, '降下天狐霆雷，杀生樱保留', thunderbolts=state.thunderbolts)
        else:
            state.sakura = []
            record_rule('burst', True, '摧毁杀生樱降下天狐霆雷', thunderbolts=state.thunderbolts)
    elif key in ('a1_strike', 'a1_stellar'):
        if not revealed(member) or member.character.ascension < 1:
            raise ValueError(f'Yae Miko {key} requires the Revelation variant and ascension 1')
        effects.damages = [stellar_skill(key) if key == 'a1_stellar' else DEFINITION.damage(key, level_mode='final')]
        record_rule('a1_strike', True, '已有 3 株杀生樱时施放战技：额外落雷')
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
    elif state is not None and slot in state.pending:
        state.pending.remove(slot)


def expire_status(request, key):
    """启示版状态结束：``charged``（强化资格）、``revelation_icd``（强化限频）、``c4_icd``（四命回能限频）。"""
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Yae Miko effect: {key}')
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'charged':
        state.charged = False
    elif key == 'revelation_icd':
        state.revelation_ready = True
    else:
        state.c4_ready = True
