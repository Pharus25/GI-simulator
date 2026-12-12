"""欧洛伦：宿灵球、超音灵眼、夜魂值与显象超感、灵相之印与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/ororon.json、constellations/ororon.json；触发时机、限频与帧数参考 gcsim。
单目标模型：宿灵球只命中一次（一命的额外弹跳不模拟），二命“每额外命中一名敌人”的提升不触发。显象超感由敌人触发感电 /
月感电（与 gcsim 一样以反应触发为准）或其他角色具有夜魂性质的伤害（``Skill.nightsoul``）触发。各限频与窗口的到期由
调用方（``expire_ororon``）或按帧适配器推进。燃素、夜魂传递、灵觉与长按跳跃不模拟。

与 gcsim 的差异：gcsim 让超音灵眼每次命中都把二命的雷元素伤害加成提高 8%（至多 32%）；这里按命座描述，单个敌人只有
基础的 8%。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import (CombatStatus, EnergyEvent, NightsoulBurstEvent, NightsoulConsumeEvent,
                                        ReactionEvent, StateEvent)
from enka.enums.gi import Element
from .definition import (CHARACTER_ID, DEFINITION, NIGHTSOUL_MAX, A1_BURST_GAIN, A1_HIT_GAIN, A1_HIT_INTERVAL,
                         A1_HIT_LIMIT, A1_WINDOW, HYPERSENSE_COST, HYPERSENSE_INTERVAL, BLESSING_DURATION, SEAL_DURATION,
                         SEAL_ENERGY, SEAL_INTERVAL, SEAL_LIMIT, C1_DURATION, C1_BONUS, C2_DURATION, C2_BONUS, C4_ENERGY,
                         C6_ATTACK, C6_DURATION, C6_MAX_STACKS, C1_NAME, C2_NAME, C4_NAME, C6_NAME,
                         OCULUS_NAME, SEAL_NAME, C2_STATUS_NAME, HYPERSENSE_NAME)
from .models import OroronState
from gi_simulator.skills.nightsoul import consumed, generated

ID = CHARACTER_ID
SOURCE = 'character:ororon'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'aimed_shot', 'charged_attack',
                 'plunge_collision', 'low_plunge', 'high_plunge')
HYPERSENSE_REACTIONS = (Reaction.ELECTRO_CHARGED, Reaction.LUNAR_CHARGED)
GAIN_ELEMENTS = (Element.HYDRO, Element.ELECTRO)
SEAL_TYPES = ('normal', 'charged', 'plunge')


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'ororon.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, OroronState())


def statuses(request):
    state = request.character_states.get(ID)
    if state is None or not state.blessing:
        return []
    return [CombatStatus(source_id=ID, target_id=ID, key='nightsoul_blessing')]


def _context(request):
    _, member = owner(request)
    state = request.character_states.get(ID)
    return member, state


# ---- 夜魂值与显象超感 -------------------------------------------------------------------------

def gain_nightsoul(state, amount):
    """获得夜魂值（上限 80 点）。返回实际增加量。"""
    before = state.nightsoul
    state.nightsoul = min(float(NIGHTSOUL_MAX), before + amount)
    return state.nightsoul - before


def trigger_hypersense(request, effects, reason):
    """突破一：拥有至少 10 点夜魂值且限频就绪时，消耗 10 点进入夜魂加持（6 秒），发动显象超感；六命叠加攻击力。
    返回是否触发。"""
    member, state = _context(request)
    if member is None or state is None or member.character.ascension < 1:
        return False
    if not state.hypersense_ready:
        record_rule('hypersense', False, '显象超感限频中', reason=reason)
        return False
    if state.nightsoul < HYPERSENSE_COST:
        record_rule('hypersense', False, '夜魂值不足 10 点', nightsoul=state.nightsoul, reason=reason)
        return False
    state.hypersense_ready = False
    state_event(effects, 'hypersense', duration=HYPERSENSE_INTERVAL)
    if not state.blessing:
        state.blessing = True
        state_event(effects, 'blessing', duration=BLESSING_DURATION)
    state.nightsoul -= HYPERSENSE_COST
    consumed(effects, ID, HYPERSENSE_COST)
    record_rule('hypersense', True, '发动显象超感', reason=reason, nightsoul=state.nightsoul)
    effects.followups.append(FollowupAction(source_id=ID, reason=HYPERSENSE_NAME, phase='after_hit',
                                            skill=DEFINITION.damage('hypersense')))
    add_c6_stack(request, effects)
    return True


def add_c6_stack(request, effects):
    """六命：显象超感后当前场上角色攻击力提升 10%（9 秒，至多 3 层，各层独立计时）。"""
    member, state = _context(request)
    if cons_of(member) < 6 or member.character.ascension < 1:
        return
    state.c6_stacks = min(C6_MAX_STACKS, state.c6_stacks + 1)
    state_event(effects, 'c6', duration=C6_DURATION)
    record_rule('c6', True, '显象超感：当前场上角色攻击力提升', stacks=state.c6_stacks)


def on_event(request, event, effects):
    """突破一：夜魂迸发获得 40 点夜魂值；敌人触发感电 / 月感电时尝试发动显象超感。"""
    member, state = _context(request)
    if member is None or state is None or member.character.ascension < 1:
        return
    if isinstance(event, NightsoulBurstEvent):
        gained = gain_nightsoul(state, A1_BURST_GAIN)
        generated(effects, ID, gained)
        record_rule('a1_gain', True, '夜魂迸发：获得夜魂值', amount=gained, nightsoul=state.nightsoul)
    elif isinstance(event, ReactionEvent) and event.reaction in HYPERSENSE_REACTIONS:
        trigger_hypersense(request, effects, event.reaction.value)


def on_party_damage(request, event, effects):
    """其他角色的水 / 雷攻击命中时获得夜魂值、其他角色的夜魂性质伤害触发显象超感；灵相之印为当前场上角色恢复能量。"""
    member, state = _context(request)
    if member is None or state is None:
        return
    skill = event.skill
    if event.source_id != ID and member.character.ascension >= 1:
        if skill.element in GAIN_ELEMENTS and state.gain_window and state.gain_ready:
            state.gain_ready = False
            state_event(effects, 'gain', duration=A1_HIT_INTERVAL)
            state.gain_count += 1
            gained = gain_nightsoul(state, A1_HIT_GAIN)
            generated(effects, ID, gained)
            record_rule('a1_gain', True, '其他角色水 / 雷元素攻击命中：获得夜魂值', amount=gained,
                        count=state.gain_count)
            if state.gain_count >= A1_HIT_LIMIT:
                state.gain_window = False
                state_event(effects, 'gain_window', 'clear')
        if skill.nightsoul:
            trigger_hypersense(request, effects, 'nightsoul_damage')
    seal_energy(request, event, effects)


def seal_energy(request, event, effects):
    """突破四灵相之印：当前场上角色普攻、重击或下落攻击命中时恢复 3 点能量（欧洛伦在后台时也为其恢复），1 秒一次，
    至多 3 次。"""
    _, state = _context(request)
    if (not state.seal or not state.seal_ready or event.source_id != event.active_id
            or event.skill.damage_type not in SEAL_TYPES):
        return
    state.seal_ready = False
    state_event(effects, 'seal_cd', duration=SEAL_INTERVAL)
    state.seal_count += 1
    effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=event.active_id,
                                             amount=SEAL_ENERGY, reason=SEAL_NAME))
    if event.active_id != ID:
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                                 amount=SEAL_ENERGY, reason=SEAL_NAME))
    record_rule('a4', True, '灵相之印：恢复元素能量', target=event.active_id, count=state.seal_count)
    if state.seal_count >= SEAL_LIMIT:
        state.seal = False
        state_event(effects, 'seal', 'clear')


# ---- 伤害与增益 --------------------------------------------------------------------------------

def _own_key(resolution):
    source = resolution.skill.source
    return source.key if source is not None and source.character_id == ID else None


def apply_hit_modifiers(request, resolution, context, effects):
    """一命：显象超感对处于夜暝的敌人伤害提升 50%（六命的显象超感不受影响，gcsim 同）。"""
    member, state = _context(request)
    if (_own_key(resolution) == 'hypersense' and cons_of(member) >= 1 and member.character.ascension >= 1
            and state.night_mark):
        resolution.buffs.append(_buff('c1', name=f'{C1_NAME}·夜暝', damage_bonus=C1_BONUS))


def after_hit(request, resolution, context, effects, health_events):
    """宿灵球命中：突破四获得灵相之印，一命施加夜暝；秘仪命中：四命恢复 8 点能量。"""
    key = _own_key(resolution)
    if not context.hit or key not in ('skill', 'burst'):
        return
    member, state = _context(request)
    if key == 'skill':
        if member.character.ascension >= 4:
            state.seal, state.seal_count, state.seal_ready = True, 0, True
            state_event(effects, 'seal', duration=SEAL_DURATION)
            state_event(effects, 'seal_cd', 'clear')
            record_rule('a4_seal', True, '宿灵球命中：获得灵相之印')
        if cons_of(member) >= 1 and member.character.ascension >= 1:
            state.night_mark = True
            state_event(effects, 'night_mark', duration=C1_DURATION)
            record_rule('c1', True, '宿灵球命中：敌人获得夜暝')
    elif cons_of(member) >= 4:
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY,
                                                 reason=C4_NAME))
        record_rule('c4', True, '秘仪命中：恢复元素能量', energy=C4_ENERGY)


def collect_buffs(request, index):
    """二命：灵式超感期间欧洛伦雷元素伤害加成 +8%；六命：当前场上角色攻击力每层 +10%。只读。"""
    own, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return []
    buffs = []
    if index == own and state.c2_active and cons_of(member) >= 2:
        buffs.append(_buff('c2', name=f'{C2_NAME}·{C2_STATUS_NAME}', elemental_damage_bonus={Element.ELECTRO: C2_BONUS}))
    if index == request.active_index and state.c6_stacks and cons_of(member) >= 6:
        buffs.append(_buff('c6', name=C6_NAME, attack_percent=C6_ATTACK * state.c6_stacks))
    return buffs


# ---- 动作 ------------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(key, level, 'final')]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('skill', level, 'final')]
        if member.character.ascension >= 1:
            state.gain_window, state.gain_count, state.gain_ready = True, 0, True
            state_event(effects, 'gain_window', duration=A1_WINDOW)
            state_event(effects, 'gain', 'clear')
            record_rule('a1_window', True, '施放战技：其他角色水 / 雷元素攻击可获得夜魂值', duration=A1_WINDOW)
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst', level, 'final')]
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='ororon.oculus', source_id=ID, name=OCULUS_NAME, target='enemy',
            duration=DEFINITION.named_parameter('oculus_duration', level),
            action=DEFINITION.action('soundwave', request.action.level, request.action.level_mode), interval=1))
        cons = cons_of(member)
        if cons >= 2:
            state.c2_active = True
            state_event(effects, 'c2', duration=C2_DURATION)
            record_rule('c2', True, '施放爆发：获得灵式超感', bonus=C2_BONUS)
        if cons >= 6 and member.character.ascension >= 1:
            effects.followups.append(FollowupAction(source_id=ID, reason=C6_NAME, phase='after_cast',
                                                    skill=DEFINITION.damage('c6_hypersense')))
            add_c6_stack(request, effects)
    elif key == 'soundwave':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('soundwave', level, 'final')]
    else:
        raise ValueError(f'Unsupported Ororon action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('blessing', 'hypersense', 'gain_window', 'gain', 'seal', 'seal_cd', 'night_mark', 'c2', 'c6')


def expire_ororon(request, key):
    """推进指定状态的到期并返回新请求（``c6`` 每次移除一层）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'blessing':
        state.blessing = False
    elif key == 'hypersense':
        state.hypersense_ready = True
    elif key == 'gain_window':
        state.gain_window = False
    elif key == 'gain':
        state.gain_ready = True
    elif key == 'seal':
        state.seal = False
    elif key == 'seal_cd':
        state.seal_ready = True
    elif key == 'night_mark':
        state.night_mark = False
    elif key == 'c2':
        state.c2_active = False
    elif key == 'c6':
        state.c6_stacks = max(0, state.c6_stacks - 1)
    else:
        raise ValueError(f'Unknown Ororon effect: {key}')
