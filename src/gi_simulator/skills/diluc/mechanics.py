"""迪卢克：逆焰之刃三段、黎明与火元素附魔、熔毁之翼与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/diluc.json、constellations/diluc.json；逆焰之刃的连续施放窗口、黎明
的命中次数与锁面板、附魔在命中时判断、四命与六命的计时参考 gcsim。一命的敌人生命值条件没有模型，由
``DilucState.c1_enemy_above_half`` 显式声明（gcsim 只在按血量模式下生效，默认不生效）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from .definition import (CHARACTER_ID, DEFINITION, INFUSION_NAME, A4_NAME, C1_NAME, C2_NAME, C4_NAME, C6_NAME,
                         SKILL_CASTS, SKILL_STAGE_KEYS, SKILL_WINDOW_SECONDS, INFUSION_SECONDS, A4_EXTRA_SECONDS,
                         A4_PYRO_BONUS, C1_DAMAGE_BONUS, C2_ATTACK, C2_DURATION, C2_MAX_STACKS, C2_INTERVAL,
                         C4_DAMAGE_BONUS, C4_DURATION, C6_DURATION, C6_HITS, C6_DAMAGE_BONUS, BURST_DOT_HITS,
                         BURST_DEFAULT_DOT_HITS, BURST_DEFAULT_EXPLOSION, BURST_PARAMS)
from .models import DilucState

ID = CHARACTER_ID
SOURCE = 'character:diluc'
NORMAL_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4')
BASIC_ATTACKS = (*NORMAL_ATTACKS, 'charged_attack', 'charged_spin', 'plunge_collision', 'low_plunge', 'high_plunge')
INFUSION_DAMAGE_TYPES = ('normal', 'charged', 'plunge')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'diluc.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, DilucState())
    state.skill_keeps_combo = cons_of(member) >= 6


def infusion_seconds(member):
    return INFUSION_SECONDS + (A4_EXTRA_SECONDS if member.character.ascension >= 4 else 0)


def own_key(request, skill):
    """迪卢克自己造成的伤害段的分量名；其他来源返回 None。"""
    if request.party[request.caster_index].character.id != ID or skill.source is None or skill.source.character_id != ID:
        return None
    return skill.source.key


# ---- Buff 与命中修正 -------------------------------------------------------------------------

def collect_buffs(request, index):
    """突破四：附魔期间火元素伤害加成；二命：每层攻击力提升（计入锁定的面板）。"""
    state = request.character_states.get(ID)
    own, member = owner(request)
    if state is None or member is None or index != own:
        return []
    result = []
    if state.infusion and member.character.ascension >= 4:
        result.append(buff('a4', name=A4_NAME, elemental_damage_bonus={Element.PYRO: A4_PYRO_BONUS}))
    if state.c2_stacks and cons_of(member) >= 2:
        result.append(buff('c2', name=C2_NAME, attack_percent=C2_ATTACK * state.c2_stacks))
    return result


def before_own_hit(request, resolution, context, effects):
    """火元素附魔（命中时判断，不能被覆盖）；一命、四命与六命的增伤。"""
    skill = resolution.skill
    key = own_key(request, skill)
    state = request.character_states.get(ID)
    _, member = owner(request)
    if key is None or state is None or member is None:
        return
    cons = cons_of(member)
    if state.infusion and skill.damage_type in INFUSION_DAMAGE_TYPES and skill.reaction_damage is None:
        if skill.element != Element.PYRO:
            resolution.skill = skill = skill.model_copy(update={'element': Element.PYRO})
            record_rule('infusion', True, f'{INFUSION_NAME}：转为火元素伤害')
    if cons >= 1 and state.c1_enemy_above_half:
        resolution.buffs.append(buff('c1', name=C1_NAME, damage_bonus=C1_DAMAGE_BONUS))
        record_rule('c1', True, '敌人生命值高于 50%，伤害提升', bonus=C1_DAMAGE_BONUS)
    if cons >= 4 and state.c4_active and skill.damage_type == 'skill':
        resolution.buffs.append(buff('c4', name=C4_NAME, damage_bonus=C4_DAMAGE_BONUS))
        record_rule('c4', True, '有节奏地释放逆焰之刃，伤害提升', bonus=C4_DAMAGE_BONUS)
    if cons >= 6 and state.c6_hits and key in NORMAL_ATTACKS:
        state.c6_hits -= 1
        resolution.buffs.append(buff('c6', name=C6_NAME, damage_bonus=C6_DAMAGE_BONUS))
        record_rule('c6', True, '逆焰之刃后的普通攻击伤害提升', bonus=C6_DAMAGE_BONUS, remaining=state.c6_hits)


def on_incoming_damage(request, effects):
    """二命：迪卢克在场上受到伤害时叠加一层（每 1.5 秒至多一次，10 秒，至多 3 层）。"""
    state = request.character_states.get(ID)
    own, member = owner(request)
    if (state is None or member is None or cons_of(member) < 2 or not request.incoming_damage
            or request.caster_index != own or request.active_index != own):
        return
    if not state.c2_ready:
        record_rule('c2', False, '受到伤害，二命间隔中')
        return
    state.c2_stacks = min(state.c2_stacks + 1, C2_MAX_STACKS)
    state.c2_ready = False
    state_event(effects, 'c2', 'refresh', C2_DURATION)
    state_event(effects, 'c2_icd', 'activate', C2_INTERVAL)
    record_rule('c2', True, '受到伤害，攻击力与攻击速度提升', stacks=state.c2_stacks)


def burst_hits(params):
    """黎明火之鸟的命中：(持续伤害次数, 爆裂是否命中)，``burst[dot=N,explosion=0|1]``，默认同 gcsim（4 次，不爆裂）。"""
    unknown = set(params) - BURST_PARAMS
    if unknown:
        raise ValueError(f'Diluc burst does not accept parameters: {", ".join(sorted(unknown))}')
    dot = params.get('dot', BURST_DEFAULT_DOT_HITS)
    explosion = params.get('explosion', BURST_DEFAULT_EXPLOSION)
    if dot not in range(BURST_DOT_HITS + 1) or explosion not in (0, 1):
        raise ValueError(f'Diluc burst needs dot in 0..{BURST_DOT_HITS} and explosion 0 or 1')
    return dot, bool(explosion)


# ---- 状态与到期 -------------------------------------------------------------------------------

EXPIRY_KEYS = ('skill_window', 'infusion', 'c2', 'c2_icd', 'c4', 'c6')


def expire_diluc(request, key):
    """清除指定状态并返回新请求：skill_window（逆焰之刃回到第一段）、infusion、c2、c2_icd（二命可再次触发）、c4、c6。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Diluc effect: {key}')
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'skill_window':
        state.skill_stage = 0
    elif key == 'infusion':
        state.infusion = False
    elif key == 'c2':
        state.c2_stacks = 0
    elif key == 'c2_icd':
        state.c2_ready = True
    elif key == 'c4':
        state.c4_active = False
    else:
        state.c6_hits = 0
    record_rule('expire', True, f'迪卢克状态到期：{key}')


def activate_c4(request):
    """显式接口：调用方确认距上一段逆焰之刃命中已 2 秒，返回四命增伤生效的新请求（之后用 expire_diluc 'c4' 结束）。"""
    request = request.model_copy(deep=True)
    activate_c4_in_place(request)
    return request


def activate_c4_in_place(request):
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or cons_of(member) < 4:
        return False
    state.c4_active = True
    record_rule('c4', True, '逆焰之刃命中 2 秒后，下一段伤害提升', duration=C4_DURATION)
    return True


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    cons = cons_of(member)
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        effects.damages = [DEFINITION.damage(key, DEFINITION.action_level(request, 'combat1'), 'final')]
    elif key in SKILL_STAGE_KEYS:
        stage = state.skill_stage
        if key != 'skill' and SKILL_STAGE_KEYS.index(key) != stage:
            raise ValueError(f'Diluc {key} requires Searing Onslaught stage {SKILL_STAGE_KEYS.index(key) + 1}')
        effects.damages = [DEFINITION.damage(f'skill_{stage + 1}', DEFINITION.action_level(request, 'combat2'), 'final')]
        if stage + 1 == SKILL_CASTS:
            state.skill_stage = 0
            state_event(effects, 'skill_window', 'clear')
        else:
            state.skill_stage = stage + 1
            state_event(effects, 'skill_window', 'refresh', SKILL_WINDOW_SECONDS)
        record_rule('skill', True, f'逆焰之刃第 {stage + 1} 段', next_stage=state.skill_stage + 1)
        if cons >= 6:
            state.c6_hits = C6_HITS
            state_event(effects, 'c6', 'refresh', C6_DURATION)
            record_rule('c6', True, '施放逆焰之刃，接下来 2 次普通攻击强化', hits=C6_HITS)
    elif key == 'skill_hold':
        raise ValueError('Diluc Searing Onslaught has no hold form; use skill')
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        dot, explosion = burst_hits(request.action.params)
        effects.damages = [DEFINITION.damage('burst_slash', level, 'final'),
                           *(DEFINITION.damage('burst_dot', level, 'final') for _ in range(dot)),
                           *([DEFINITION.damage('burst_explosion', level, 'final')] if explosion else [])]
        state.infusion = True
        duration = infusion_seconds(member)
        state_event(effects, 'infusion', 'refresh', duration)
        record_rule('burst', True, f'获得{INFUSION_NAME}', duration=duration, dot=dot, explosion=explosion)
    else:
        raise ValueError(f'Unsupported Diluc action: {key}')
    return effects
