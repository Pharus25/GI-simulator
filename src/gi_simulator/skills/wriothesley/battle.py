"""莱欧斯利的时间相关特例：战技 / 冲刺后保留普攻段数、六命冰锥、退场解除寒烈的惩裁、产球、四命攻速与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import PARTICLE_GATE_FRAMES, C4_ACTIVE_SPEED, C4_PARTY_SPEED
from .mechanics import EXPIRY_KEYS, NORMAL_HITS, enhanced, expire_in_place, rebuke_ready, record_rule


def adjust_timing(ctx, key, previous, timing, origins):
    """六命：惩戒·凌跃拳与额外冰锥同帧命中（gcsim）。"""
    if key != 'charged_attack' or origins.get('hit_frames') != 'builtin' or ctx.state is None:
        return
    if constellation_level(ctx.member.character, ctx.member.constellation) >= 6 and rebuke_ready(
            ctx.world, ctx.state, ctx.member):
        timing.hit_frames = [*timing.hit_frames, timing.hit_frames[-1]]
        # 凌跃拳为钝击，冰锥不是（gcsim 的 StrikeTypeDefault）。
        timing.hit_applications[len(timing.hit_frames) - 1] = AttachmentConfig(blunt=False)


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
            or (source.key == 'charged_attack' and ctx.state.vaulting)):
        return
    if ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES)
        ctx.particles(1, 'cryo')


def attack_speed(ctx):
    return C4_ACTIVE_SPEED / 100 if ctx.state is not None and ctx.state.c4_active else 0


def party_attack_speed(ctx, actor):
    return C4_PARTY_SPEED / 100 if ctx.state is not None and ctx.state.c4_party else 0


def expire_state(ctx, key, target):
    name = key.removeprefix('wriothesley.')
    if not key.startswith('wriothesley.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, combo_keys=frozenset({'skill', 'dash'}), adjust_timing=adjust_timing,
                         before_switch=before_switch, resolved=resolved, attack_speed=attack_speed,
                         party_attack_speed=party_attack_speed, expire_state=expire_state)
