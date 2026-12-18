"""达达利亚：远程 / 近战状态、断流与断流·闪 / 斩 / 爆、诸武精通与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/tartaglia.json、constellations/tartaglia.json；时序按 gcsim。
单目标模型：断流只记一个敌人。填写敌人生命值并击败时，二命回复 4 点能量；断流·破不另做一段伤害。
断流·闪 / 斩 / 爆是触发命中后的追加攻击（``followups``）；四命的周期触发由按帧战斗安排（``c4_flash`` /
``c4_slash`` 动作）。
"""
from gi_simulator.engine.action_log import emit_trace
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from .definition import (CHARACTER_ID, DEFINITION, RIPTIDE_NAME, FLASH_NAME, SLASH_NAME, BLAST_NAME, RANGED_BURST_NAME, FLASH_HITS,
                         FLASH_ICD, SLASH_ICD, A1_EXTENSION, PASSIVE_NORMAL_LEVEL, C1_COOLDOWN_REDUCTION, COOLDOWN_TABLE,
                         TIMEOUT_COOLDOWN_FRAMES)
from .models import TartagliaState

ID = CHARACTER_ID
SOURCE = 'character:tartaglia'
RANGED_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4', 'normal_attack_5',
                  'normal_attack_6', 'aimed_shot', 'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge')
MELEE_ATTACKS = {
    **{f'melee_normal_attack_{i}': (f'melee_normal_attack_{i}',) for i in range(1, 6)},
    'melee_normal_attack_6': ('melee_normal_attack_6_hit_1', 'melee_normal_attack_6_hit_2'),
    'melee_charged_attack': ('melee_charged_attack_hit_1', 'melee_charged_attack_hit_2'),
}
MELEE_HITS = frozenset(name for names in MELEE_ATTACKS.values() for name in names)
AIMED = ('aimed_shot', 'charged_attack')
RIPTIDE_ATTACKS = ('riptide_flash', 'riptide_slash', 'riptide_blast')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def state_event(effects, key, duration=None, operation='refresh'):
    effects.state_events.append(StateEvent(source_id=ID, key=f'tartaglia.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, TartagliaState())


# ---- 诸武精通 --------------------------------------------------------------------------------

def normal_level_bonuses(request):
    """诸武精通：达达利亚在队伍中时，全队普通攻击天赋等级 +1。"""
    _, member = owner(request)
    if member is None:
        return []
    emit_trace('talent_bonus_read', SOURCE, '诸武精通：队伍普通攻击等级提高', mechanism_id=f'{SOURCE}.passive',
               status='info', normal_level_bonus=PASSIVE_NORMAL_LEVEL)
    return [PASSIVE_NORMAL_LEVEL]


# ---- 近战状态 --------------------------------------------------------------------------------

def enter_melee(state, level):
    """进入近战状态：记录本次的战技最终等级，重置六命标记。"""
    state.melee, state.skill_level, state.melee_burst = True, level, False
    record_rule('melee', True, '进入近战状态', skill_level=level)


def exit_melee(state):
    """回到远程状态；返回六命是否清除战技冷却（本次近战状态中施放过尽灭水光）。不在近战状态时返回 None。"""
    if state is None or not state.melee:
        return None
    reset = state.melee_burst
    state.melee, state.melee_burst = False, False
    record_rule('melee_end', True, '回到远程状态')
    if reset:
        record_rule('c6', True, '尽灭水光：清除魔王武装·狂澜的冷却时间')
    return reset


def skill_cooldown_frames(elapsed, cons, *, timeout=False):
    """回到远程状态时的战技冷却（帧），按近战状态持续帧数分段（gcsim）；一命降低 20%（向下取整）。"""
    if timeout:
        frames = TIMEOUT_COOLDOWN_FRAMES
    else:
        frames = next((base + (elapsed if add else 0) for limit, base, add in COOLDOWN_TABLE if elapsed < limit),
                      TIMEOUT_COOLDOWN_FRAMES)
    if cons >= 1:
        frames = int(frames * (100 - C1_COOLDOWN_REDUCTION) / 100)
    return frames


# ---- 断流 ------------------------------------------------------------------------------------

def riptide_duration(member, level=10):
    """断流持续时间（秒）：上游 10 秒，突破一延长 8 秒。"""
    base = DEFINITION.named_parameter('riptide_duration', level)
    return base + (A1_EXTENSION if member.character.ascension >= 1 else 0)


def apply_riptide(state, member, effects, reason):
    """施加或刷新断流。新施加时发出 ``activate``（按帧战斗据此开始四命计时），刷新时发出 ``refresh``。"""
    operation = 'refresh' if state.riptide else 'activate'
    state.riptide = True
    state_event(effects, 'riptide', riptide_duration(member), operation)
    record_rule('riptide', True, f'施加{RIPTIDE_NAME}（{reason}）', refreshed=operation == 'refresh')


def clear_riptide(state, effects):
    state.riptide = False
    state_event(effects, 'riptide', operation='clear')


def _followup(effects, key, level, reason):
    effects.followups.append(FollowupAction(source_id=ID, reason=reason, phase='after_hit',
                                            skill=DEFINITION.damage(key, level, 'final')))


def attack_level(request, state):
    """普攻天赋最终等级：取最近一次普攻天赋动作的等级；尚未出手时按队员声明的普攻等级（未声明为 10 级）
    加诸武精通（四命断流·闪）。"""
    if state.attack_level is not None:
        return state.attack_level
    _, member = owner(request)
    base = member.talents.normal if member.talents is not None else 10
    return DEFINITION.talent_level('combat1', base, cons_of(member), 'base', normal_bonus=PASSIVE_NORMAL_LEVEL)


def trigger_flash(effects, level, reason=FLASH_NAME):
    for _ in range(FLASH_HITS):
        _followup(effects, 'riptide_flash', level, reason)


def try_flash(state, effects, level):
    if not state.riptide or state.flash_icd:
        record_rule('flash', False, '未触发断流·闪', riptide=state.riptide, icd=state.flash_icd)
        return
    state.flash_icd = True
    state_event(effects, 'flash_icd', FLASH_ICD)
    trigger_flash(effects, level)
    record_rule('flash', True, '满蓄力瞄准射击引发断流·闪')


def try_slash(state, effects):
    if not state.melee or not state.riptide or state.slash_icd:
        return
    state.slash_icd = True
    state_event(effects, 'slash_icd', SLASH_ICD)
    _followup(effects, 'riptide_slash', state.skill_level, SLASH_NAME)
    record_rule('slash', True, '近战攻击引发断流·斩')


def own_source(request, resolution):
    source = resolution.skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source


def after_hit(request, resolution, context, effects, health_events):
    """命中后的断流规则，顺序按 gcsim 的命中回调：

    - 瞄准射击：先判定断流·闪（满蓄力且敌人已处于断流），再施加断流（满蓄力，或近战状态下的非满蓄力），
      最后判定断流·斩（近战状态）。因此第一发满蓄力瞄准射击只施加断流。
    - 近战普攻 / 重击：突破四暴击时施加断流，再判定断流·斩（同一次命中即可引发）。
    - 魔弹一闪施加断流；尽灭水光命中处于断流的敌人时清除断流并引发断流·爆（断流·斩间隔中不触发）。
    """
    if not context.hit:
        return
    source = own_source(request, resolution)
    if source is None:
        return
    key = source.key
    state = request.character_states[ID]
    _, member = owner(request)
    if key in AIMED:
        if key == 'charged_attack':
            try_flash(state, effects, source.level)
        if key == 'charged_attack' or state.melee:
            apply_riptide(state, member, effects, '瞄准射击')
        try_slash(state, effects)
    elif key in MELEE_HITS:
        if member.character.ascension >= 4 and context.critical:
            apply_riptide(state, member, effects, '水形剑')
            record_rule('a4', True, '近战暴击施加断流')
        try_slash(state, effects)
    elif key == 'burst':
        apply_riptide(state, member, effects, RANGED_BURST_NAME)
    elif key == 'burst_melee':
        if not state.riptide or state.slash_icd:
            record_rule('blast', False, '未引发断流·爆', riptide=state.riptide, slash_icd=state.slash_icd)
            return
        clear_riptide(state, effects)
        _followup(effects, 'riptide_blast', source.level, BLAST_NAME)
        record_rule('blast', True, '尽灭水光引发断流·爆，清除断流')


# ---- 动作 ------------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in RANGED_ATTACKS:
        if state.melee:
            raise ValueError(f'Tartaglia {key} requires Ranged Stance; melee attacks are melee_normal_attack_N / '
                             'melee_charged_attack')
        level = DEFINITION.action_level(request, 'combat1')
        state.attack_level = level
        effects.damages = [DEFINITION.damage(key, level, 'final')]
    elif key in MELEE_ATTACKS:
        if not state.melee:
            raise ValueError(f'Tartaglia {key} requires Melee Stance (cast the skill first)')
        effects.damages = [DEFINITION.damage(name, state.skill_level, 'final') for name in MELEE_ATTACKS[key]]
    elif key == 'skill':
        if state.melee:
            raise ValueError('Recasting the skill returns to Ranged Stance: use skill_exit')
        level = DEFINITION.action_level(request, 'combat2')
        enter_melee(state, level)
        effects.damages = [DEFINITION.damage('skill', level, 'final')]
        state_event(effects, 'melee', DEFINITION.named_parameter('melee_duration', level), 'activate')
    elif key == 'skill_exit':
        if not state.melee:
            raise ValueError('Tartaglia is not in Melee Stance')
        exit_melee(state)
        state_event(effects, 'melee', operation='clear')
    elif key == 'burst':
        if state.melee:
            raise ValueError('Tartaglia casts burst_melee (Light of Obliteration) in Melee Stance')
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst', level, 'final')]
        refund = DEFINITION.named_parameter('burst_refund', level)
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=refund,
                                                 reason=RANGED_BURST_NAME))
        record_rule('burst', True, '魔弹一闪返还元素能量', energy=refund)
    elif key == 'burst_melee':
        if not state.melee:
            raise ValueError('Light of Obliteration requires Melee Stance')
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst_melee', level, 'final')]
        if cons_of(member) >= 6:
            state.melee_burst = True
    elif key in ('c4_flash', 'c4_slash'):
        # 四命：不受也不影响断流·闪 / 斩各自的触发间隔。
        if cons_of(member) < 4 or not state.riptide:
            raise ValueError(f'{key} requires constellation 4 and an opponent affected by Riptide')
        if key == 'c4_flash':
            effects.damages = [DEFINITION.damage('riptide_flash', attack_level(request, state), 'final')
                               for _ in range(FLASH_HITS)]
        else:
            effects.damages = [DEFINITION.damage('riptide_slash', state.skill_level, 'final')]
        record_rule('c4', True, f'深渊之灾·凝水盛放：触发{FLASH_NAME if key == "c4_flash" else SLASH_NAME}')
    else:
        raise ValueError(f'Unsupported Tartaglia action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('riptide', 'flash_icd', 'slash_icd', 'melee')


def expire_tartaglia(request, key):
    """推进指定状态的到期并返回新请求：``riptide``、``flash_icd``、``slash_icd`` 或 ``melee``（回到远程状态）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return None
    if key == 'riptide':
        state.riptide = False
    elif key == 'flash_icd':
        state.flash_icd = False
    elif key == 'slash_icd':
        state.slash_icd = False
    elif key == 'melee':
        return exit_melee(state)
    else:
        raise ValueError(f'Unknown Tartaglia effect: {key}')
    return None
