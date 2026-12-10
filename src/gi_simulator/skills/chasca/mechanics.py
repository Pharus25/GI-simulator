"""恰斯卡：夜魂加持、多重瞄准（点按与追影弹装填）、索魂命袭、突破与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/chasca.json、constellations/chasca.json；装填算法、帧数、附着与产球参考
gcsim。单目标模型：追影弹与索魂弹全部命中同一敌人。随机部分（附灵转化、焕光追影弹与溢光索魂弹的元素分配、流焰追影弹
的元素）由调用方给出：``load_magazine`` / ``burst_elements`` / ``burning_element`` 接受 ``rng``（返回 [0, 1) 的函数），
不提供时按队伍顺序确定性分配。夜魂值随时间的消耗、加持结束的时机、六命「命袭」的获得与到期由按帧适配器推进。
未模拟：燃素与夜魂传递、长按战技的下落攻击、一命在非战斗状态下的消耗降低。

与 gcsim 的差异：gcsim 的多重瞄准点按使用普攻一段倍率与普攻等级，普通形态的普攻按段数下标而不是命中帧排程、第四段
只有一箭；这里按本地天赋数据（点按倍率来自战技，第三段两箭、第四段三箭）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import CombatStatus, EnergyEvent, NightsoulConsumeEvent, StateEvent
from .definition import (CHARACTER_ID, DEFINITION, CONVERTIBLE, MAGAZINE, SKILL_NIGHTSOUL, A1_CHANCE, A1_BONUS,
                         A1_MAX_STACKS, C1_CHANCE, C4_ENERGY, C6_CRIT_DAMAGE, DASH_NIGHTSOUL, EXIT_EPSILON, A1_NAME,
                         C2_NAME, C4_NAME, C6_NAME, SHELL_NAME, SHINING_NAME, BURNING_NAME, GALE_NAME, SOULSEEKER_NAME,
                         RADIANT_NAME, TAP_NAME, SPIRIT_NAME, C6_STATUS_NAME)
from .models import ChascaInputs, ChascaState

ID = CHARACTER_ID
SOURCE = 'character:chasca'
ELEMENT_NAMES = {'anemo': '风', 'pyro': '火', 'hydro': '水', 'cryo': '冰', 'electro': '雷'}
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',) * 2,
    'normal_attack_4': ('normal_attack_4',) * 3,
    'aimed_shot': ('aimed_shot',),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
GROUNDED = frozenset(('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4', 'aimed_shot',
                      'charged_attack'))
SHELLS = ('shadowhunt_shell', 'shining_shell')
TAP = 'multitarget_normal'
VOLLEYS = {f'charged_shadowhunt_{n}': n for n in range(1, MAGAZINE + 1)}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation='refresh', duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'chasca.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, ChascaState())


def statuses(request):
    state = request.character_states.get(ID)
    if state is None or not state.blessing:
        return []
    return [CombatStatus(source_id=ID, target_id=ID, key='nightsoul_blessing')]


def validate_switch(request, active_index):
    """夜魂加持期间恰斯卡悬浮在空中，不能切换角色（gcsim 同）。"""
    state = request.character_states.get(ID)
    if (state is not None and state.blessing and request.party[request.active_index].character.id == ID
            and request.party[active_index].character.id != ID):
        raise ValueError("Chasca cannot switch out during Nightsoul's Blessing: recast the skill (skill_exit) "
                         'or wait until her Nightsoul points run out')


# ---- 队伍元素 --------------------------------------------------------------------------------

def party_elements(request):
    """队伍中火、水、冰、雷元素角色的元素（按队伍顺序，每名角色一项）。"""
    elements = []
    for member in request.party:
        element = member.character.element.name.lower()
        if element in CONVERTIBLE:
            elements.append(element)
    return elements


def unique_elements(request):
    return list(dict.fromkeys(party_elements(request)))


def spirit_stacks(request):
    """突破一的焕影之灵层数：每种可转化元素一层；二命再加一层（至多 3 层）。"""
    _, member = owner(request)
    if member is None or member.character.ascension < 1:
        return 0
    stacks = len(unique_elements(request)) + (1 if cons_of(member) >= 2 else 0)
    return min(A1_MAX_STACKS, stacks)


def spirit_bonus(request):
    """焕光追影弹伤害提升（百分点）：15% / 35% / 65%。"""
    return A1_BONUS[spirit_stacks(request)]


def conversion_chance(request):
    """附灵转化几率：突破一按可转化元素种类 33.3% / 66.7% / 100%，一命再提高 33.3%（至多 100%）。"""
    _, member = owner(request)
    unique = unique_elements(request)
    if member is None or member.character.ascension < 1 or not unique:
        return 0.0
    return min(1.0, A1_CHANCE[len(unique)] + (C1_CHANCE if cons_of(member) >= 1 else 0))


def _pick(options, rng):
    return options[min(len(options) - 1, int(rng() * len(options)))]


def load_magazine(request, rng=None):
    """一次多重瞄准的六枚子弹元素（按装填顺序）。

    第一、二枚为风元素；第三枚按附灵转化几率转化为随机一种可转化元素（一命时第二枚随之转化）；队伍中有至少 3 / 2 / 1 名
    可转化元素角色时，第四 / 五 / 六枚从这些角色的元素中不放回地随机抽取（gcsim 同）。``rng`` 为 ``None`` 时确定性装填：
    附灵转化只在几率为 100% 时发生并取第一种元素，第六、五、四枚依次取队伍顺序中的第一、二、三名角色。"""
    members, unique = party_elements(request), unique_elements(request)
    magazine = ['anemo'] * MAGAZINE
    chance = conversion_chance(request)
    _, member = owner(request)
    if rng is None:
        if chance >= 1:
            magazine[2] = unique[0]
            if cons_of(member) >= 1:
                magazine[1] = unique[0]
        for slot, element in zip((5, 4, 3), members):
            magazine[slot] = element
        return magazine
    if unique and chance > 0 and not rng() > chance:
        magazine[2] = _pick(unique, rng)
        if cons_of(member) >= 1:
            magazine[1] = _pick(unique, rng)
    pool = []
    for slot, needed in ((3, 3), (4, 2), (5, 1)):
        if len(members) < needed:
            continue
        if not pool:
            pool = list(members)
        index = min(len(pool) - 1, int(rng() * len(pool)))
        magazine[slot] = pool[index]
        pool[index] = pool[-1]
        pool.pop()
    return magazine


def burst_elements(request, rng=None):
    """溢光索魂弹的元素：每名可转化元素角色两枚，依次对应前几枚索魂弹；``rng`` 打乱顺序（gcsim 同），否则按队伍顺序。"""
    elements = party_elements(request) * 2
    if rng is not None:
        for i in range(len(elements) - 1, 0, -1):
            j = min(i, int(rng() * (i + 1)))
            elements[i], elements[j] = elements[j], elements[i]
    return elements


def burning_element(request, rng=None):
    """流焰追影弹的转化元素（随机一种可转化元素）；没有可转化元素时为 ``None``（风元素）。"""
    unique = unique_elements(request)
    if not unique:
        return None
    return unique[0] if rng is None else _pick(unique, rng)


def magazine_of(request, state):
    inputs = request.character_inputs.get(ID)
    if isinstance(inputs, ChascaInputs) and inputs.magazine is not None:
        return list(inputs.magazine)
    return list(state.magazine) if state.magazine else load_magazine(request)


def fired_order(magazine, loaded):
    """后装填的先发射：返回发射顺序的子弹元素。"""
    return list(reversed(magazine[:loaded]))


# ---- 夜魂值 ----------------------------------------------------------------------------------

def enter_blessing(state, level):
    state.blessing, state.nightsoul, state.skill_level = True, float(SKILL_NIGHTSOUL), level
    record_rule('blessing', True, '进入夜魂加持', nightsoul=SKILL_NIGHTSOUL)


def exit_blessing(state):
    """夜魂加持结束（耗尽或再次施放）。返回是否原本处于加持中。"""
    if state is None or not state.blessing:
        return False
    state.blessing, state.nightsoul = False, 0.0
    record_rule('blessing_end', True, '夜魂加持结束')
    return True


def consume_nightsoul(state, effects, amount):
    """消耗夜魂值并通知全队；不足 0.001 点时发出结束加持的状态事件（gcsim 同）。返回实际消耗量。"""
    if not state.blessing or amount <= 0:
        return 0.0
    before = state.nightsoul
    state.nightsoul = max(0.0, before - amount)
    used = before - state.nightsoul
    if used > 0:
        effects.emitted_events.append(NightsoulConsumeEvent(source_id=ID, amount=used))
    if state.nightsoul < EXIT_EPSILON:
        state_event(effects, 'blessing', 'clear')
    return used


# ---- 伤害 ------------------------------------------------------------------------------------

def _named(skill, name, element=None):
    update = {'name': name}
    if element is not None and element != 'anemo':
        update['element'] = Element[element.upper()]
    return skill.model_copy(update=update)


def shell_skill(element, level):
    if element == 'anemo':
        return _named(DEFINITION.damage('shadowhunt_shell', level, 'final'), SHELL_NAME)
    return _named(DEFINITION.damage('shining_shell', level, 'final'), f'{SHINING_NAME}（{ELEMENT_NAMES[element]}）', element)


def burning_shell(element, level):
    """突破四流焰追影弹：风元素为追影弹的 150%，转化时为焕光追影弹的 150%。"""
    if element is None:
        return _named(DEFINITION.damage('burning_shell', level, 'final'), BURNING_NAME)
    return _named(DEFINITION.damage('burning_shining_shell', level, 'final'),
                  f'{BURNING_NAME}（{ELEMENT_NAMES[element]}）', element)


def _inputs(request):
    inputs = request.character_inputs.get(ID)
    return inputs if isinstance(inputs, ChascaInputs) else ChascaInputs()


def c6_buff():
    return _buff('c6', name=f'{C6_NAME}·{C6_STATUS_NAME}', crit_damage=C6_CRIT_DAMAGE)


def _own_skill(request, resolution):
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return None
    return source.key


def apply_hit_modifiers(request, resolution, context, effects):
    """突破一：焕光追影弹伤害提升；六命「命袭」：本次多重瞄准的追影弹与焕光追影弹暴击伤害提升 120%。"""
    key = _own_skill(request, resolution)
    if key not in SHELLS:
        return
    if key == 'shining_shell':
        bonus = spirit_bonus(request)
        if bonus:
            resolution.buffs.append(_buff('a1', name=f'{A1_NAME}·{SPIRIT_NAME}', damage_bonus=bonus))
    if _inputs(request).c6_instant:
        resolution.buffs.append(c6_buff())


def after_hit(request, resolution, context, effects, health_events):
    """二命：每次多重瞄准首个命中的焕光追影弹追加 400% 攻击力的对应元素伤害；四命：溢光索魂弹命中恢复 1.5 点能量，
    每次施放首个命中追加 400% 攻击力的对应元素伤害。"""
    key = _own_skill(request, resolution)
    if key not in ('shining_shell', 'radiant_shell') or not context.hit:
        return
    _, member = owner(request)
    state = request.character_states[ID]
    cons = cons_of(member)
    element = resolution.skill.element.name.lower()
    if key == 'shining_shell' and cons >= 2 and state.c2_ready:
        state.c2_ready = False
        record_rule('c2', True, '焕光追影弹命中：追加对应元素范围伤害', element=element)
        effects.followups.append(FollowupAction(source_id=ID, reason=C2_NAME, phase='after_hit',
                                                skill=_named(DEFINITION.damage('c2_blast'), C2_NAME, element)))
    if key == 'radiant_shell' and cons >= 4:
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY,
                                                 reason=C4_NAME))
        if state.c4_ready:
            state.c4_ready = False
            record_rule('c4', True, '溢光索魂弹命中：追加对应元素范围伤害', element=element)
            effects.followups.append(FollowupAction(source_id=ID, reason=C4_NAME, phase='after_hit',
                                                    skill=_named(DEFINITION.damage('c4_blast'), C4_NAME, element)))


# ---- 动作 ------------------------------------------------------------------------------------

def _volley(request, state, count, effects):
    inputs = _inputs(request)
    _, member = owner(request)
    if inputs.c6_instant and (count != MAGAZINE or cons_of(member) < 6 or member.character.ascension < 1):
        raise ValueError('C6 instant charge requires constellation 6, ascension 1 and a full magazine')
    loaded = count if inputs.loaded is None else inputs.loaded
    if loaded > count:
        raise ValueError(f'charged_shadowhunt_{count} cannot load {loaded} shells')
    level = DEFINITION.action_level(request, 'combat2')
    fired = fired_order(magazine_of(request, state), loaded)
    state.c2_ready = True
    record_rule('magazine', True, '多重瞄准发射追影弹', loaded=loaded, shells=fired, c6=inputs.c6_instant)
    effects.damages = [shell_skill(element, level) for element in fired]


def _burst(request, effects):
    level = DEFINITION.action_level(request, 'combat3')
    inputs = _inputs(request)
    elements = burst_elements(request) if inputs.burst_elements is None else list(inputs.burst_elements)
    if sorted(elements) != sorted(burst_elements(request)):
        raise ValueError('burst_elements must contain two entries per Pyro/Hydro/Cryo/Electro party member')
    request.character_states[ID].c4_ready = True
    damages = [_named(DEFINITION.damage('burst', level, 'final'), GALE_NAME)]
    for i in range(MAGAZINE):
        if i < len(elements):
            damages.append(_named(DEFINITION.damage('radiant_shell', level, 'final'),
                                  f'{RADIANT_NAME}（{ELEMENT_NAMES[elements[i]]}）', elements[i]))
        else:
            damages.append(_named(DEFINITION.damage('soulseeker_shell', level, 'final'), SOULSEEKER_NAME))
    effects.damages = damages


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        if state.blessing and key in GROUNDED:
            raise ValueError("Chasca uses multitarget_normal / charged_shadowhunt_N during Nightsoul's Blessing")
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(part, level, 'final') for part in BASIC_ATTACKS[key]]
    elif key == 'skill':
        if state.blessing:
            raise ValueError("Recasting the skill ends Nightsoul's Blessing: use skill_exit")
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('resonance', level, 'final')]
        enter_blessing(state, level)
        state_event(effects, 'blessing', 'activate')
    elif key == 'skill_exit':
        if not state.blessing:
            raise ValueError("skill_exit requires Nightsoul's Blessing")
        exit_blessing(state)
        state_event(effects, 'blessing', 'clear')
    elif key == TAP:
        if _inputs(request).loaded == 0:
            record_rule('tap', False, '夜魂加持已在点按命中前结束')
        else:
            if not state.blessing:
                raise ValueError(f"{TAP} requires Nightsoul's Blessing")
            level = DEFINITION.action_level(request, 'combat2')
            effects.damages = [_named(DEFINITION.damage('multitarget_tap', level, 'final'), TAP_NAME)]
    elif key in VOLLEYS:
        if not state.blessing:
            raise ValueError(f"{key} requires Nightsoul's Blessing")
        _volley(request, state, VOLLEYS[key], effects)
    elif key == 'blessing_dash':
        if not state.blessing:
            raise ValueError("blessing_dash requires Nightsoul's Blessing")
        consume_nightsoul(state, effects, DASH_NIGHTSOUL)
    elif key == 'burst':
        _burst(request, effects)
    elif key == 'burning_shell':
        _, member = owner(request)
        if member.character.ascension < 4:
            raise ValueError('Burning Shadowhunt Shell requires ascension 4')
        element = _inputs(request).burning_element
        if element is not None and element not in unique_elements(request):
            raise ValueError('burning_element must be the element of a Pyro/Hydro/Cryo/Electro party member')
        effects.damages = [burning_shell(element, DEFINITION.action_level(request, 'combat2'))]
    else:
        raise ValueError(f'Unsupported Chasca action: {key}')
    return effects
