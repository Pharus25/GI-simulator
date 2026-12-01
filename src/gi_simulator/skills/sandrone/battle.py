"""桑多涅的时间相关特例：解算重击的命中帧与时长、解算功率自然降低、辉映同步、四命延迟与到期。"""
import math
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from gi_simulator.skills.stellar import current_radiance
from .definition import (CA_WINDUP, CA_FIRST_TICK, CA_ENDLAG, CA_DEFAULT_ENDLAG, BEAM_INTERVAL,
                         DECAY_PER_TICK, DECAY_TICK_FRAMES, OFF_FIELD_DECAY_MULTIPLIER, C4_DELAY_FRAMES)
from .mechanics import (CHARGE_PARAMS, EXPIRY_KEYS, change_power, end_decoding, expire_in_place,
                        plan_charged_attack)

SWEEP_ICD = AttachmentConfig(icd_group='sandrone.sweep', icd_frames=84, icd_sequence=[1.0, 0.0])
BEAM_ICD = AttachmentConfig(icd_group='sandrone.beam')
PARTICLE_ICD_FRAMES = 150  # gcsim：射线与棱晶弹产球 2.5 秒一次


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def sync_radiance(ctx):
    value = current_radiance(ctx)
    if ctx.state is not None and ctx.state.radiance != value:
        ctx.state.radiance = value


def adjust_timing(ctx, key, previous, timing, origins, memory=None):
    """``memory['switch_at']``：上一次重击功率达到上限后切换为功率过载的绝对帧（gcsim 延迟 19 帧）。"""
    state = ctx.state
    if key != 'charged_attack' or state is None:
        return
    sync_radiance(ctx)
    memory = {} if memory is None else memory
    # 普攻、战技、爆发、重击之后的前摇已包含在其后摇中；待机、冲刺、跳跃、切人起手另需 25 帧。
    windup = 0 if previous in ('normal', 'charged', 'skill', 'burst') else CA_WINDUP
    origin = ctx.frame + windup + CA_FIRST_TICK
    switch_at = memory.get('switch_at')
    pending = state.overdrive and switch_at is not None and switch_at > ctx.frame
    state.overdrive_switch = int(switch_at - origin) if pending else None
    plan = plan_charged_attack(state, _cons(ctx), ctx.action_params)
    memory['switch_at'] = origin + plan.switch if plan.switch != math.inf else None
    origin -= ctx.frame
    timing.hit_frames = [float(origin + frame) for frame, _ in plan.hits]
    timing.hit_applications = {i: (BEAM_ICD if kind in ('beam', 'cluster') else SWEEP_ICD)
                               for i, (_, kind) in enumerate(plan.hits)}
    # gcsim：解算结束（exitCA）的下一帧即可接下一动作，后摇从首跳起算，两者取较晚者。
    end = origin + plan.exit + 1
    memory['exit_at'] = ctx.frame + end
    timing.duration_frames = float(max(end, origin + CA_DEFAULT_ENDLAG + 1))
    timing.transition_frames = {k: float(max(end, origin + v + 1)) for k, v in CA_ENDLAG.items()}
    beams = sum(1 for _, kind in plan.hits if kind == 'beam')
    if beams:
        timing.particle_frame = float(origin + BEAM_INTERVAL)
        timing.particle_count = float(1 + (beams - 1) * BEAM_INTERVAL // PARTICLE_ICD_FRAMES)
        timing.particle_delay_frames = 100.0


def prepare_inputs(ctx, execution):
    sync_radiance(ctx)


def battle_adapter():
    # 每场战斗一个实例：解算功率自然降低的计时链只保留一条。
    running = {'version': None, 'switch_at': None, 'exit_at': None, 'charge': 0}

    def timing(ctx, key, previous, action_timing, origins):
        if key != 'charged_attack':
            return
        adjust_timing(ctx, key, previous, action_timing, origins, running)
        # 解算结束的下一帧计入功率提升并开始自然降低（gcsim 实时提升功率；集束射线、过载射击可晚于结束命中）。
        running['charge'] += 1
        charge = running['charge']
        ctx.schedule(running['exit_at'], lambda: exit_decoding(ctx, charge))

    def exit_decoding(ctx, charge):
        state = ctx.state
        if charge != running['charge'] or not state.decoding:
            return
        end_decoding(state, ctx.member)
        start_decay(ctx)

    def start_decay(ctx):
        state = ctx.state
        if state is None or state.decoding or state.power <= 0 or running['version'] is not None:
            return
        version = running['version'] = ctx.version('decay')
        ctx.schedule(ctx.frame + DECAY_TICK_FRAMES, lambda: decay(ctx, version))

    def decay(ctx, version):
        state = ctx.state
        if not ctx.current('decay', version):
            return
        if state.decoding or state.power <= 0:
            running['version'] = None
            return
        rate = DECAY_PER_TICK * (OFF_FIELD_DECAY_MULTIPLIER if ctx.active_id != ctx.owner else 1)
        change_power(state, -rate, ctx.member)
        ctx.schedule(ctx.frame + DECAY_TICK_FRAMES, lambda: decay(ctx, version))

    def finish(ctx, execution):
        # 战技降低功率等动作结束后，若功率仍有剩余，开始每 0.5 秒自然降低。
        start_decay(ctx)

    def followup_delay(ctx, followup, ordinal):
        key = followup.skill.source.key if followup.skill.source else ''
        return C4_DELAY_FRAMES if key.startswith('c4_') else None

    def expire_state(ctx, key, target):
        name = key.removeprefix('sandrone.')
        if not key.startswith('sandrone.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(normal_count=3, action_params={'charged_attack': CHARGE_PARAMS}, adjust_timing=timing, prepare_inputs=prepare_inputs, finish=finish,
                         followup_delay=followup_delay, expire_state=expire_state)
