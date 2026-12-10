"""莉奈娅：露米三形态、元素爆发治疗、月结晶修正、突破天赋与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/linnea.json、constellations/linnea.json；
露米攻击节奏见 definition.py（LUNABASE 时间轴）；连续投喂动作帧与爆发治疗间隔未查到，使用默认值。
露米伤害默认按命中时莉奈娅实时属性结算（PeriodicEffect 不设 snapshot=True）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff, StatConversion
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin
from gi_simulator.skills import lunar
from .definition import (
    CHARACTER_ID, DEFINITION, A1_NAME, A1_SHRED, A1_GLEAM_SHRED, A4_NAME, A4_MASTERY_RATIO,
    BURST_NAME, C1_NAME, C1_STACKS, C1_DURATION, C1_MAX_STACKS, C1_DEFENSE_RATIO,
    C1_MEGATON_MAX_STACKS, C1_MEGATON_DEFENSE_RATIO, C2_NAME, C2_DURATION, C2_CRIT_DAMAGE,
    C2_MEGATON_CRIT_DAMAGE, C4_NAME, C4_DURATION, C4_DEFENSE_PERCENT, C6_NAME, C6_CONSUME_MULT,
    C6_BONUS_MULT, C6_GLEAM_ELEVATION, CATALOG_NAME, LUMI_ATTACKS_PER_CYCLE, LUMI_NAME, LUNAR_BASE_PER_100, LUNAR_BASE_MAX,
)
from .models import LinneaState

ID = CHARACTER_ID
SOURCE = 'character:linnea'
LCR = Reaction.LUNAR_CRYSTALLIZE
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',),
    'aimed_shot': ('aimed_shot',),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'linnea.{key}', operation=operation, duration=duration))


def lunar_skill(key, level):
    return DEFINITION.damage(key, level, 'final').model_copy(update={'reaction_damage': LCR})


def gleam(request):
    """队伍月兆为「月兆·满辉」。"""
    return lunar.moonsign_level(request) >= 2


def own_defense(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)['defense']


def _moonsign_members(request):
    members = set()
    for context in lunar.party_capabilities(request):
        members |= context.moonsign_members
    explicit = getattr(request, 'reaction_context', None)
    if explicit is not None:
        members |= explicit.moonsign_members
    return members


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, LinneaState())
    cons = cons_of(member)
    if state.catalog_stacks and cons < 1:
        raise ValueError('Linnea Field Catalog stacks require constellation 1')
    if state.c2_active and cons < 2:
        raise ValueError('Linnea C2 window requires constellation 2')
    if state.c4_active and cons < 4:
        raise ValueError('Linnea C4 window requires constellation 4')


def reaction_capabilities(request):
    """月兆祝赐：队伍的水元素结晶转为月结晶；莉奈娅计为月兆角色。"""
    return lunar.capabilities(ID, {LCR})


# ---- 露米与突破一 ---------------------------------------------------------------------------

def apply_lumi_shred(request, effects, member, duration):
    """突破一：露米在场时降低敌人岩元素抗性 15%，月兆·满辉时再降低 15%。"""
    if member.character.ascension < 1:
        record_rule('a1', False, '未解锁突破一天赋')
        return
    shred = A1_SHRED + (A1_GLEAM_SHRED if gleam(request) else 0)
    effects.applied_effects.append(AppliedEffect(
        effect_id='linnea.a1_shred', source_id=ID, target='enemy', duration=duration, origin=origin('a1'),
        buff=_buff('a1', name=A1_NAME, elemental_resistance_shred={Element.GEO: shred})))
    record_rule('a1', True, f'{A1_NAME}：敌人岩抗降低', shred=shred, duration=duration)


def grant_catalog(effects, state, member, reason):
    """一命/六命：获得「历览编录」，层数统一刷新 10 秒。"""
    cons = cons_of(member)
    if cons < 1:
        return
    if cons >= 6:
        state.catalog_stacks = C1_MAX_STACKS
        record_rule('c6', True, f'获得满层{CATALOG_NAME}', reason=reason, stacks=state.catalog_stacks)
    else:
        state.catalog_stacks = min(C1_MAX_STACKS, state.catalog_stacks + C1_STACKS)
        record_rule('c1', True, f'获得{CATALOG_NAME}', reason=reason, stacks=state.catalog_stacks)
    state_event(effects, 'c1', 'refresh', C1_DURATION)


# ---- 命中与反应 -----------------------------------------------------------------------------

def _own_skill(request, skill):
    return (request.party[request.caster_index].character.id == ID and skill.source is not None
            and skill.source.character_id == ID)


def apply_hit_modifiers(request, resolution, context, effects):
    """标记本次直接月结晶命中是否为百万吨重锤，供 prepare_reaction_damage 区分消耗规则。"""
    skill = resolution.skill
    if not _own_skill(request, skill) or not context.hit:
        return
    if skill.source.key == 'lumi_megaton':
        request.character_states[ID].megaton_pending = True


def after_direct_hit(request, resolution, context, effects, health_events):
    """百万吨重锤命中后，露米从究极厉害形态切换至普通厉害形态（持续时间不变）；露米已离场时不改形态。"""
    skill = resolution.skill
    if not _own_skill(request, skill) or not context.hit or skill.source.key != 'lumi_megaton':
        return
    state = request.character_states[ID]
    if not state.lumi_active:
        record_rule('lumi', False, '百万吨重锤命中时露米已离场，不切换形态')
        return
    state.lumi_form = 'normal'
    state.lumi_attack_index = 0
    record_rule('lumi', True, '百万吨重锤命中，露米切换至普通厉害形态')


def reaction_state(request, event, effects):
    """月笼谐奏：一命/六命获得历览编录；二命水岩暴伤 +40%；四命莉奈娅与场上角色防御 +25%。"""
    if event.kind != 'moondrift_harmony':
        return
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states[ID]
    cons = cons_of(member)
    if cons >= 1:
        grant_catalog(effects, state, member, '月笼谐奏')
    if cons >= 2:
        state.c2_active = True
        state_event(effects, 'c2', 'refresh', C2_DURATION)
        record_rule('c2', True, '月笼谐奏：水/岩角色暴伤提升', duration=C2_DURATION)
    if cons >= 4:
        state.c4_active = True
        state_event(effects, 'c4', 'refresh', C4_DURATION)
        record_rule('c4', True, '月笼谐奏：莉奈娅与当前场上角色防御力提升', duration=C4_DURATION)


def prepare_reaction_damage(request, damage, effects):
    """月结晶（含直接月结晶）：月兆祝赐基础伤害、一命/六命历览编录、二命百万吨重锤暴伤、六命满辉擢升。"""
    if damage.reaction != LCR:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    cons = cons_of(member)
    is_megaton = state.megaton_pending
    state.megaton_pending = False

    defense = own_defense(request)
    base = lunar.base_bonus(defense, 100, LUNAR_BASE_PER_100, LUNAR_BASE_MAX)
    fields = {'base_damage_bonus': base}

    if cons >= 1 and state.catalog_stacks:
        per_consume = C6_CONSUME_MULT if cons >= 6 else 1
        max_times = C1_MEGATON_MAX_STACKS if is_megaton else 1
        times = min(max_times, state.catalog_stacks // per_consume)
        if times > 0:
            consumed = times * per_consume
            state.catalog_stacks -= consumed
            if state.catalog_stacks == 0:
                state_event(effects, 'c1', 'clear')
            ratio = C1_MEGATON_DEFENSE_RATIO if is_megaton else C1_DEFENSE_RATIO
            if cons >= 6:
                ratio *= C6_BONUS_MULT
            addition = defense * (ratio * times / 100)
            fields['additive_base_damage'] = addition
            record_rule('c1', True, f'消耗 {consumed} 层{CATALOG_NAME}提升月结晶基础伤害',
                        consumed=consumed, times=times, addition=addition, remaining=state.catalog_stacks)
        else:
            record_rule('c1', False, f'{CATALOG_NAME}剩余层数不足本次消耗', remaining=state.catalog_stacks)

    if cons >= 2 and state.c2_active and is_megaton:
        fields['crit_damage'] = C2_MEGATON_CRIT_DAMAGE
        record_rule('c2', True, '百万吨重锤暴击伤害额外提升', crit_damage=C2_MEGATON_CRIT_DAMAGE)

    if cons >= 6 and gleam(request):
        fields['elevation'] = C6_GLEAM_ELEVATION
        record_rule('c6', True, '月兆·满辉：月结晶伤害擢升', elevation=C6_GLEAM_ELEVATION)

    for contribution in damage.contributors:
        contribution.modifiers.append(ReactionModifier(name='莉奈娅·月结晶修正', reactions={LCR}, **fields))
    record_rule('lunar_base', True, '月结晶反应修正', **fields)


# ---- 常驻与窗口属性 -------------------------------------------------------------------------

def collect_buffs(request, index):
    """突破四精通、二命水岩暴伤、四命防御力提升。只读。"""
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if member is None:
        return []
    result = []
    cons = cons_of(member)

    if member.character.ascension >= 4:
        active_id = request.party[request.active_index].character.id
        recipient_index = request.active_index if active_id in _moonsign_members(request) else own_index
        if index == recipient_index:
            if recipient_index == own_index:
                result.append(_buff('a4', name=A4_NAME, extra=True, conversions=[
                    StatConversion(source='defense', target='elemental_mastery', ratio=A4_MASTERY_RATIO / 100)]))
            else:
                em = resolve_member_stats(request, own_index, non_extra=True)['defense'] * (A4_MASTERY_RATIO / 100)
                result.append(_buff('a4', name=A4_NAME, extra=True, elemental_mastery=em))

    if state is not None and cons >= 2 and state.c2_active:
        if request.party[index].character.element in (Element.HYDRO, Element.GEO):
            result.append(_buff('c2', name=C2_NAME, crit_damage=C2_CRIT_DAMAGE))

    if state is not None and cons >= 4 and state.c4_active:
        copies = (1 if index == own_index else 0) + (1 if index == request.active_index else 0)
        if copies:
            result.append(_buff('c4', name=C4_NAME, defense_percent=C4_DEFENSE_PERCENT * copies))

    return result


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('lumi', 'c1', 'c2', 'c4')


def expire_linnea(request, key):
    """结束指定状态并返回新请求：lumi、c1、c2 或 c4。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'lumi':
        # 突破一减抗只在露米在场时生效，随露米一起移除。
        request.enemy_buffs[:] = [entry for entry in request.enemy_buffs
                                  if not isinstance(entry, AppliedEffect) or entry.effect_id != 'linnea.a1_shred']
        state.lumi_active = False
        state.lumi_form = 'super'
        state.lumi_attack_index = 0
        state.can_feed = False
    elif key == 'c1':
        state.catalog_stacks = 0
    elif key == 'c2':
        state.c2_active = False
    elif key == 'c4':
        state.c4_active = False
    else:
        raise ValueError(f'Unknown Linnea effect: {key}')
    record_rule('expire', True, f'莉奈娅状态 {key} 结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def _has_moondrift(request, state):
    return state.moondrift or bool(getattr(request, 'moondrift', False))


def lumi_heavy_next(request, state):
    """超厉害形态的下一次攻击是否为加力重锤：三次一轮的第三次，且附近存在月笼。"""
    return (state.lumi_form == 'super' and state.lumi_attack_index == LUMI_ATTACKS_PER_CYCLE - 1
            and _has_moondrift(request, state))


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        if key != 'plunge_collision':
            state.can_feed = False
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        duration = DEFINITION.named_parameter('lumi_duration', level)
        state.skill_level = level
        state.lumi_active = True
        state.lumi_form = 'super'
        state.lumi_attack_index = 0
        state.can_feed = True
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='linnea.lumi', source_id=ID, name=LUMI_NAME, target='enemy', duration=duration,
            action=DEFINITION.action('lumi_tick', level, 'final')))
        apply_lumi_shred(request, effects, member, duration)
        grant_catalog(effects, state, member, '施放元素战技')
        record_rule('lumi', True, '以超厉害形态召唤露米', duration=duration, level=level)
    elif key == 'skill_feed':
        if not state.lumi_active or state.lumi_form != 'super' or not state.can_feed:
            raise ValueError('skill_feed requires Lumi in super form and Linnea skill as the immediately preceding action '
                             '(within 30 frames after it ends)')
        state.can_feed = False
        # 连续点按期间露米处于究极厉害形态，不进行周期攻击；百万吨重锤命中后转为普通厉害形态。
        state.lumi_form = 'ultimate'
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [lunar_skill('lumi_megaton', level)]
        record_rule('lumi', True, '连续点按投喂，露米发动百万吨重锤')
    elif key == 'lumi_tick':
        if not state.lumi_active:
            raise ValueError('lumi_tick requires Lumi on the field')
        # 露米的后台攻击不是队伍动作，不打断「上一个动作是战技」的投喂前置条件。
        heavy = lumi_heavy_next(request, state)
        if state.lumi_form == 'super':
            state.lumi_attack_index = (state.lumi_attack_index + 1) % LUMI_ATTACKS_PER_CYCLE
        if heavy:
            effects.damages = [lunar_skill('lumi_heavy', state.skill_level)]
            record_rule('lumi', True, '露米超厉害形态·加力重锤')
        else:
            effects.damages = [
                DEFINITION.damage('lumi_pummel', state.skill_level, 'final'),
                DEFINITION.damage('lumi_pummel', state.skill_level, 'final'),
            ]
            record_rule('lumi', True, f'露米{state.lumi_form}形态·捶捶乱打')
    elif key == 'burst':
        state.can_feed = False
        level = DEFINITION.action_level(request, 'combat3')
        heal_duration = DEFINITION.named_parameter('burst_heal_duration', level)
        effects.healings.append(HealingEffect(
            healing=Healing(
                name=BURST_NAME, scaling_stat='defense',
                multiplier=DEFINITION.named_parameter('burst_initial_heal_percent', level) * 100,
                flat=DEFINITION.named_parameter('burst_initial_heal_flat', level)),
            target='party'))
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='linnea.burst_heal', source_id=ID, name=BURST_NAME, target='party', duration=heal_duration,
            action=DEFINITION.action('heal_tick', level, 'final')))
        skill_level = DEFINITION.action_level(request, 'combat2')
        lumi_duration = DEFINITION.named_parameter('lumi_duration', skill_level)
        if not state.lumi_active:
            state.lumi_active = True
            state.lumi_form = 'super'
            state.lumi_attack_index = 0
            state.skill_level = skill_level
            record_rule('lumi', True, '元素爆发以超厉害形态召唤露米', duration=lumi_duration)
        else:
            record_rule('lumi', True, '元素爆发重置露米持续时间（形态不变）', form=state.lumi_form, duration=lumi_duration)
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='linnea.lumi', source_id=ID, name=LUMI_NAME, target='enemy', duration=lumi_duration,
            action=DEFINITION.action('lumi_tick', state.skill_level, 'final')))
        apply_lumi_shred(request, effects, member, lumi_duration)
    elif key == 'heal_tick':
        level = DEFINITION.action_level(request, 'combat3')
        effects.healings.append(HealingEffect(
            healing=Healing(
                name=BURST_NAME, scaling_stat='defense',
                multiplier=DEFINITION.named_parameter('burst_tick_heal_percent', level) * 100,
                flat=DEFINITION.named_parameter('burst_tick_heal_flat', level)),
            target='active'))
    else:
        raise ValueError(f'Unsupported Linnea action: {key}')
    return effects
