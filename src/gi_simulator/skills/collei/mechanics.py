"""柯莱：普攻、瞄准射击、拂花偈叶、猫猫秘宝、突破一/四与命座规则。

规则来源：genshin-db ChineseSimplified/talents/collei.json、constellations/collei.json；
动作帧、附着、快照与产球参考 gcsim（internal/characters/collei/）。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    aimed_shot,
    burst_explosion,
    burst_leap,
    c6_mini_cuilein,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    plunge_collision,
    skill_hit,
    sprout,
)
from .definition import (
    AIM_PARAMS,
    C1_ENERGY_RECHARGE,
    C1_NAME,
    C4_DURATION,
    C4_EM_BONUS,
    C4_NAME,
    CHARACTER_ID,
    CONSTELLATION_NAMES,
    DEFAULT_TRAVEL,
    DEFINITION,
    NORMAL_PARAMS,
    TALENT_NAMES,
)
from .models import ColleiInputs, ColleiState

ID = CHARACTER_ID
SOURCE = 'character:collei'

NORMALS = tuple(f'normal_attack_{step}' for step in range(1, 5))
BASIC_ATTACKS = {
    'normal_attack_1': normal_attack_1,
    'normal_attack_2': normal_attack_2,
    'normal_attack_3': normal_attack_3,
    'normal_attack_4': normal_attack_4,
    'aimed_shot': aimed_shot,
    'plunge_collision': plunge_collision,
    'low_plunge': low_plunge,
    'high_plunge': high_plunge,
}

DENDRO_REACTIONS = frozenset((
    Reaction.BURNING,
    Reaction.QUICKEN,
    Reaction.AGGRAVATE,
    Reaction.SPREAD,
    Reaction.BLOOM,
    Reaction.HYPERBLOOM,
    Reaction.BURGEON,
    Reaction.LUNAR_BLOOM,
))


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def ascension_of(member) -> int:
    return getattr(member.character, 'ascension', 6)


def is_active_character(request: ActionRequest, character_id: int) -> bool:
    idx = getattr(request, 'active_index', 0)
    if 0 <= idx < len(request.party):
        return request.party[idx].character.id == character_id
    return False


def origin(key: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{key}')


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace(
        'character_mechanism',
        SOURCE,
        message,
        mechanism_id=f'{SOURCE}.{key}',
        status='triggered' if applied else 'skipped',
        owner_id=ID,
        **details,
    )


def _buff(key: str, *, name: str, **fields) -> Buff:
    buff = Buff(name=name, **fields)
    register_buff_source(buff, origin(key))
    return buff


def parse_travel(params: dict[str, int], *, default: int = DEFAULT_TRAVEL) -> int:
    for key in params:
        if key not in NORMAL_PARAMS:
            raise ValueError(f'collei: unsupported parameter {key!r}')
    travel = params.get('travel', default)
    if travel < 0:
        raise ValueError(f'collei: travel must be non-negative, got {travel}')
    return travel


def parse_aim_params(params: dict[str, int], inputs: ColleiInputs | None = None) -> tuple[int, int]:
    for key in params:
        if key not in AIM_PARAMS:
            raise ValueError(f'collei: unsupported charged_attack parameter {key!r}')
    hold = inputs.hold if inputs is not None and inputs.hold is not None else params.get('hold', 1)
    if hold not in (0, 1):
        raise ValueError(f'collei: invalid hold param {hold}, expected 0 or 1')
    travel = params.get('travel', DEFAULT_TRAVEL)
    if travel < 0:
        raise ValueError(f'collei: travel must be non-negative, got {travel}')
    return hold, travel


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    owner_idx, member = owner(request)
    if member is None or owner_idx != index:
        return []
    if cons_of(member) >= 1 and not is_active_character(request, ID):
        return [_buff('c1', name=f'{C1_NAME}·后台充能', energy_recharge=C1_ENERGY_RECHARGE)]
    return []


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    effects = ActionEffects()
    _, member = owner(request)
    cons = cons_of(member) if member is not None else 0

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages.append(BASIC_ATTACKS[key](level=level, level_mode='final'))
        return effects

    if key == 'charged_attack':
        level = DEFINITION.action_level(request, 'combat1')
        raw_inputs = request.character_inputs.get(ID)
        inputs = raw_inputs if isinstance(raw_inputs, ColleiInputs) else None
        hold, _ = parse_aim_params(request.action.params, inputs)
        fn = aimed_shot if hold == 0 else charged_attack
        effects.damages.append(fn(level=level, level_mode='final'))
        return effects

    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        hit = skill_hit(level=level, level_mode='final')
        # 飞叶轮去程与回程两段伤害
        effects.damages.extend((hit, hit))
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(burst_explosion(level=level, level_mode='final'))
        if cons >= 4:
            for idx, party_member in enumerate(request.party):
                if party_member.character.id == ID:
                    continue
                effects.applied_effects.append(AppliedEffect(
                    effect_id='collei.c4_em',
                    source_id=ID,
                    target='member',
                    target_index=idx,
                    duration=C4_DURATION,
                    origin=origin('c4'),
                    buff=_buff('c4', name=f'{C4_NAME}·元素精通', elemental_mastery=C4_EM_BONUS),
                ))
            record_rule('c4', True, f'{C4_NAME}：其他队员元素精通 +{int(C4_EM_BONUS)}，持续 {int(C4_DURATION)} 秒')
        return effects

    if key == 'leap':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(burst_leap(level=level, level_mode='final'))
        return effects

    if key == 'sprout':
        effects.damages.append(sprout())
        return effects

    if key == 'c6_mini_cuilein':
        effects.damages.append(c6_mini_cuilein())
        return effects

    raise ValueError(f'Unknown collei action: {key!r}')
