"""莱欧斯利的时间相关特例：战技 / 冲刺后保留普攻段数、六命冰锥、退场解除寒烈的惩裁、产球、四命攻速与到期；
启示版的辉映同步、六命星超导冰锥的命中确认与四命辉映攻速。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from gi_simulator.skills.stellar import current_radiance
from .definition import (PARTICLE_GATE_FRAMES, C4_ACTIVE_SPEED, C4_PARTY_SPEED, C4_REV_ACTIVE_SPEED,
                         C4_REV_PARTY_SPEED)
from .mechanics import (EXPIRY_KEYS, ICICLE_KEYS, NORMALS, NORMAL_HITS, enhanced, expire_in_place, luster_icicle, luster_ready,
                        n5_icicle, radiant, rebuke_ready, record_rule)

HIT_CURSOR = 'wriothesley.hit'


def sync_radiance(ctx):
    value = current_radiance(ctx)
    if ctx.state is not None and ctx.state.radiance != value:
        ctx.state.radiance = value


def _extra_hit(timing):
    timing.hit_frames = [*timing.hit_frames, timing.hit_frames[-1]]


def adjust_timing(ctx, key, previous, timing, origins):
    """六命：惩戒·凌跃拳与额外冰锥同帧命中（gcsim）；启示版的强化第五段 / 凌跃拳冰锥同样与主命中同帧。
    普攻的下一动作不早于本段最后一次命中（gcsim CanQueueAfter），攻击速度（金流监督三层等）缩短后也是如此。"""
    if key in NORMALS and timing.hit_frames:
        floor = max(timing.hit_frames)
        for transition, value in timing.transition_frames.items():
            if origins.get('transition_frames.' + transition) == 'builtin' and value < floor:
                timing.transition_frames[transition] = floor
    if origins.get('hit_frames') != 'builtin' or ctx.state is None:
        return
    sync_radiance(ctx)
    world, state, member = ctx.world, ctx.state, ctx.member
    if key == 'normal_attack_5' and n5_icicle(world, state, member):
        _extra_hit(timing)
    if key != 'charged_attack':
        return
    if luster_ready(world, state, member):
        if luster_icicle(world, state, member):
            _extra_hit(timing)
    elif constellation_level(member.character, member.constellation) >= 6 and rebuke_ready(world, state, member):
        _extra_hit(timing)
        # 凌跃拳为钝击，冰锥不是（gcsim 的 StrikeTypeDefault）。
        timing.hit_applications[len(timing.hit_frames) - 1] = AttachmentConfig(blunt=False)


def prepare_hit(ctx, execution, hit_context):
    """同步辉映；启示版六命冰锥在主命中结算（扣血 / 凌跃拳治疗）之后确认：寒烈的惩裁强化中且仍处于辉映（gcsim）。"""
    sync_radiance(ctx)
    if execution.actor != ctx.owner or ctx.state is None:
        return
    damages = execution.effects.damages
    index = execution.cursors.get(HIT_CURSOR, 0)
    execution.cursors[HIT_CURSOR] = index + 1
    source = damages[index].source if index < len(damages) else None
    if source is None:
        return
    if source.key == 'normal_attack_5' and any(d.source and d.source.key in ICICLE_KEYS for d in damages):
        # 冰锥复制第五段的面板（gcsim 同一快照），不受第五段扣血叠加的检偿之敕影响。
        ctx.freeze_stats(execution)
    if source.key not in ICICLE_KEYS:
        return
    if not (enhanced(ctx.world, ctx.state) and radiant(ctx.state, ctx.member)):
        hit_context.hit = False
        record_rule('c6_revelation_icicle', False, '冰锥未触发：不处于强化状态或辉映·星超导')


def sample_cast(ctx, execution):
    """重击（含凌跃拳）与黑金狼噬在施放时锁定面板（gcsim 施放时 Snapshot，命中沿用）。"""
    if execution.actor == ctx.owner and getattr(execution.action, 'key', '') in ('charged_attack', 'burst'):
        ctx.freeze_stats(execution)


def before_switch(ctx):
    """退场时解除寒烈的惩裁（检偿之敕的攻击力加成仍按原时长保留，gcsim 同）。"""
    if ctx.state is not None and ctx.state.chilling and ctx.active_id == ctx.owner:
        ctx.state.chilling = False
        ctx.invalidate_state('wriothesley.chilling')
        record_rule('chilling_end', True, '退场：寒烈的惩裁解除')


def resolved(ctx, execution, skill):
    """强化斥逐拳与惩戒·凌跃拳每次命中产 1 个冰元素微粒，2 秒一次（gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner:
        return
    if not ((source.key in NORMAL_HITS and enhanced(ctx.world, ctx.state))
            or source.key == 'normal_attack_5_icicle'
            or (source.key == 'charged_attack' and ctx.state.vaulting)):
        return
    if ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES)
        ctx.particles(1, 'cryo')


def _c4_radiance(ctx):
    """启示版四命：处于辉映·星超导时的常驻攻速（gcsim 读取实时的北极星领域状态）。"""
    return (ctx.state is not None and constellation_level(ctx.member.character, ctx.member.constellation) >= 4
            and ctx.member.revelation and current_radiance(ctx) == 'stellar_conduct')


def attack_speed(ctx):
    if ctx.state is None:
        return 0
    if ctx.state.c4_active:
        return C4_ACTIVE_SPEED / 100
    # 溢出治疗的攻速仍在时不叠加（全队 10% 由 party_attack_speed 给出）。
    return C4_REV_ACTIVE_SPEED / 100 if not ctx.state.c4_party and _c4_radiance(ctx) else 0


def party_attack_speed(ctx, actor):
    if ctx.state is None:
        return 0
    if ctx.state.c4_party:
        return C4_PARTY_SPEED / 100
    return C4_REV_PARTY_SPEED / 100 if actor != ctx.owner and _c4_radiance(ctx) else 0


def expire_state(ctx, key, target):
    name = key.removeprefix('wriothesley.')
    if not key.startswith('wriothesley.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, combo_keys=frozenset({'skill', 'dash'}), adjust_timing=adjust_timing,
                         prepare_hit=prepare_hit, sample_cast=sample_cast, before_switch=before_switch, resolved=resolved, attack_speed=attack_speed,
                         party_attack_speed=party_attack_speed, expire_state=expire_state)
