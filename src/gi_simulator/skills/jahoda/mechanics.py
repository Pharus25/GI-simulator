"""雅珂达：奇策·财富分配方案的秘藏瓶与猫猫球、秘器·猎人的七道具的协调器、突破天赋与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/jahoda.json、constellations/jahoda.json；装填量、帧数、附着冷却与
突破一的计数方式参考 gcsim。显式接口中施放战技即清空秘藏瓶（``JahodaInputs.absorb`` / ``filled`` 给出装填结果）；
按帧战斗由适配器（battle.py）安排掠影追袭的装填、清空、猫猫球与协调器，再以后台动作结算各段伤害与治疗。
"""
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect
from gi_simulator.models.base import parse_element
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from gi_simulator.skills import lunar
from .definition import (
    CHARACTER_ID, DEFINITION, ABSORB_ELEMENTS, ROBOT_COUNT, A1_PYRO_DAMAGE, A1_HYDRO_HEALING, A1_ELECTRO_ROBOTS,
    A1_CRYO_INTERVAL, A4_THRESHOLD, A4_MASTERY, A4_DURATION, C6_CRIT_RATE, C6_CRIT_DAMAGE, C6_DURATION,
    ROBOT_INTERVAL_FRAMES, FLASK_MAX, A4_NAME, C6_NAME, FLASK_NAME, ROBOT_NAME,
)
from .models import JahodaInputs, JahodaState

ID = CHARACTER_ID
SOURCE = 'character:jahoda'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2', 'normal_attack_2'),
    'normal_attack_3': ('normal_attack_3',),
    'aimed_shot': ('aimed_shot',),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
FLASK_KEYS = ('flask_unfilled', 'flask_filled')
MEOWBALL_KEYS = ('meowball', 'meowball_c1')
ROBOT_KEYS = {f'robot_{element}': element for element in ABSORB_ELEMENTS}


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


def gleam(request):
    """队伍月兆为「月兆·满辉」。"""
    return lunar.moonsign_level(request) >= 2


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, JahodaState())
    if state.flask_gauge and state.flask_element is None:
        raise ValueError(f"Jahoda's {FLASK_NAME} needs an absorbed element to hold any gauge")
    if state.meowballs and state.flask_element is None:
        raise ValueError(f"Jahoda's Meowballs need an absorbed {FLASK_NAME} element")


def reaction_capabilities(request):
    """月兆祝赐·檐上趱行：雅珂达计为月兆角色（不开启月反应）。"""
    return lunar.capabilities(ID)


def moonsign_members(request):
    """队伍中的月兆角色（六命的对象）。"""
    members = set()
    for context in lunar.party_capabilities(request):
        members |= context.moonsign_members
    return members


def absorb_element(present, preferred=None):
    """吸收的元素：``preferred``（秘藏瓶已吸收的元素）优先，其次按火、水、雷、冰的顺序；没有时为 None。"""
    order = ((preferred,) if preferred else ()) + tuple(e for e in ABSORB_ELEMENTS if e != preferred)
    return next((element for element in order if element in present), None)


# ---- 突破一与二命：索酬的巧计 ------------------------------------------------------------------

def a1_elements(request, member):
    """队伍中火、水、雷、冰元素角色数量最多的元素（数量相同时按此顺序；没有则不生效）；二命且月兆·满辉时还记录剩余
    元素中数量最多的一种。未突破一为空。"""
    if member.character.ascension < 1:
        return ()
    counts = {element: 0 for element in ABSORB_ELEMENTS}
    for m in request.party:
        name = m.character.element.name.lower()
        if name in counts:
            counts[name] += 1
    chosen = []
    for _ in range(2 if cons_of(member) >= 2 and gleam(request) else 1):
        remaining = [e for e in ABSORB_ELEMENTS if e not in chosen and counts[e] > 0]
        if not remaining:
            break
        chosen.append(max(remaining, key=lambda e: (counts[e], -ABSORB_ELEMENTS.index(e))))
    return tuple(chosen)


def robot_count(request, member):
    return ROBOT_COUNT + (A1_ELECTRO_ROBOTS if 'electro' in a1_elements(request, member) else 0)


def robot_interval(request, member):
    """协调器攻击间隔（帧，gcsim 取整）；冰元素减少 10%。"""
    if 'cryo' in a1_elements(request, member):
        return int(ROBOT_INTERVAL_FRAMES * (100 - A1_CRYO_INTERVAL) / 100)
    return ROBOT_INTERVAL_FRAMES


# ---- 奇策·财富分配方案 ------------------------------------------------------------------------

def reset_flask(state):
    state.pursuit, state.flask_element, state.flask_gauge, state.meowballs = False, None, 0, False


def fill_flask_damage(request, effects, state, member, level):
    """秘藏瓶装满后清空：更高的风元素伤害；月兆·满辉时开始发射猫猫球，六命使月兆角色暴击提升 20 秒。"""
    effects.damages = [DEFINITION.damage('flask_filled', level, 'final')]
    if not gleam(request):
        return
    state.meowballs = True
    record_rule('meowball', True, f'{FLASK_NAME}装满，开始发射猫猫球', element=state.flask_element)
    if cons_of(member) < 6:
        return
    targets = moonsign_members(request)
    record_rule('c6', True, '月兆角色暴击提升', crit_rate=C6_CRIT_RATE, crit_damage=C6_CRIT_DAMAGE)
    for index, m in enumerate(request.party):
        if m.character.id not in targets:
            continue
        effect = AppliedEffect(
            effect_id='jahoda.c6', source_id=ID, target='member', target_index=index, duration=C6_DURATION,
            origin=origin('c6'), buff=_buff('c6', name=C6_NAME, crit_rate=C6_CRIT_RATE, crit_damage=C6_CRIT_DAMAGE))
        effects.immediate_effects.append(effect)
        effects.applied_effects.append(effect)


def cast_skill(request, effects, state, member):
    """施放战技：重置秘藏瓶并停止发射猫猫球；未延后时立即按显式输入清空秘藏瓶。"""
    reset_flask(state)
    inputs = request.character_inputs.get(ID) or JahodaInputs()
    if inputs.defer:
        return
    level = DEFINITION.action_level(request, 'combat2')
    if inputs.filled:
        if inputs.absorb is None:
            raise ValueError(f'A filled {FLASK_NAME} needs an absorbed element (JahodaInputs.absorb)')
        state.flask_element, state.flask_gauge = inputs.absorb, FLASK_MAX
        fill_flask_damage(request, effects, state, member, level)
    else:
        state.flask_element = inputs.absorb
        effects.damages = [DEFINITION.damage('flask_unfilled', level, 'final')]


def meowball_damage(state, level, key):
    if state.flask_element is None:
        raise ValueError(f'Meowballs need an absorbed {FLASK_NAME} element')
    return DEFINITION.damage(key, level, 'final').model_copy(update={'element': parse_element(state.flask_element)})


# ---- 秘器·猎人的七道具 ------------------------------------------------------------------------

def robot_ratio(request, member):
    """协调器伤害的攻击力倍率乘数：突破一火元素时为原本的 130%。"""
    return A1_PYRO_DAMAGE / 100 if 'pyro' in a1_elements(request, member) else 1


def robot_damage(request, member, level, element):
    """协调器伤害（吸收的元素）。给出 ``JahodaInputs.robot_attack`` 时倍率记为 0，基于该攻击力的伤害值在命中前作为
    附加基础伤害加入（与 gcsim 的 FlatDmg 相同，仍受增伤、暴击与抗性影响）。"""
    inputs = request.character_inputs.get(ID)
    if inputs is not None and inputs.robot_attack is not None:
        key = 'robot_snapshot'
    else:
        key = 'robot_a1' if 'pyro' in a1_elements(request, member) else 'robot'
    return DEFINITION.damage(key, level, 'final').model_copy(update={'element': parse_element(element)})


def apply_hit_modifiers(request, resolution, context, effects):
    """协调器伤害按吸收元素时的攻击力（``JahodaInputs.robot_attack``）加入附加基础伤害。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key != 'robot_snapshot':
        return
    inputs = request.character_inputs.get(ID)
    if inputs is None or inputs.robot_attack is None:
        return
    _, member = owner(request)
    level = DEFINITION.action_level(request, 'combat3')
    bonus = DEFINITION.parameter('combat3', 'param2', level) * inputs.robot_attack * robot_ratio(request, member)
    resolution.additive_base_damage += bonus
    resolution.modifier_usages.append(BuffUsage(
        name=f'{ROBOT_NAME}（吸收元素时的攻击力）', origin=origin('burst'), recipient_id=ID,
        values={'additive_base_damage': bonus}, category='modifier'))


def health_ratio(request, index):
    health = request.health_states.get(request.party[index].character.id)
    return 1.0 if health is None else health.current / health.maximum


def lowest_health_index(request):
    """生命值比例最低的存活角色（相同时取队伍中靠前者；未跟踪生命值时视为全满，即第一名角色，gcsim 同）。"""
    alive = [i for i in range(len(request.party))
             if (h := request.health_states.get(request.party[i].character.id)) is None or h.current > 0]
    return min(alive, key=lambda i: health_ratio(request, i)) if alive else None


def robot_heal(request, effects, member, level):
    """协调器治疗当前场上角色；其生命值高于 70% 时，突破四使其元素精通提升，并额外治疗生命值最低的角色。"""
    multiplier = A1_HYDRO_HEALING / 100 if 'hydro' in a1_elements(request, member) else 1

    def healing(name, attack, flat):
        return Healing(name=name, multiplier=DEFINITION.named_parameter(attack, level) * 100 * multiplier,
                       flat=DEFINITION.named_parameter(flat, level) * multiplier)

    active = request.active_index
    if health_ratio(request, active) > A4_THRESHOLD / 100:
        if member.character.ascension >= 4:
            record_rule('a4', True, '当前场上角色元素精通提升', target=request.party[active].character.id,
                        mastery=A4_MASTERY)
            effect = AppliedEffect(
                effect_id='jahoda.a4', source_id=ID, target='member', target_index=active, duration=A4_DURATION,
                origin=origin('a4'), buff=_buff('a4', name=A4_NAME, elemental_mastery=A4_MASTERY))
            effects.immediate_effects.append(effect)
            effects.applied_effects.append(effect)
        lowest = lowest_health_index(request)
        if lowest is not None:
            effects.healings.append(HealingEffect(
                healing=healing(f'{ROBOT_NAME} · 最低生命值角色额外治疗', 'extra_heal_attack', 'extra_heal_flat'),
                target='member', target_index=lowest))
    effects.healings.append(HealingEffect(
        healing=healing(f'{ROBOT_NAME} · 治疗', 'robot_heal_attack', 'robot_heal_flat'), target='active'))


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    _, member = owner(request)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'skill':
        cast_skill(request, effects, state, member)
    elif key == 'skill_recast':
        if not state.pursuit:
            raise ValueError('Recasting the skill requires Shadow Pursuit (cast skill first)')
        # 按帧战斗：清空由适配器在施放帧安排（结算 flask_unfilled / flask_filled）。
    elif key == 'flask_unfilled':
        effects.damages = [DEFINITION.damage(key, DEFINITION.action_level(request, 'combat2'), 'final')]
    elif key == 'flask_filled':
        fill_flask_damage(request, effects, state, member, DEFINITION.action_level(request, 'combat2'))
    elif key in MEOWBALL_KEYS:
        effects.damages = [meowball_damage(state, DEFINITION.action_level(request, 'combat2'), key)]
    elif key == 'burst':
        effects.damages = [DEFINITION.damage('burst', DEFINITION.action_level(request, 'combat3'), 'final')]
    elif key in ROBOT_KEYS:
        effects.damages = [robot_damage(request, member, DEFINITION.action_level(request, 'combat3'), ROBOT_KEYS[key])]
    elif key == 'robot_heal':
        robot_heal(request, effects, member, DEFINITION.action_level(request, 'combat3'))
    else:
        raise ValueError(f'Unsupported Jahoda action: {key}')
    return effects
