"""赛诺的时间相关特例：形态动作与段数切换、末途真眼时序与冲刺延长、技能与冥祭双冷却、产球、一命攻速与退场解除。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import normal_attack_ongoing
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.events import StateEvent
from gi_simulator.skills.stellar import current_radiance
from .definition import (
    A1_BOLT_COUNT,
    C1_ATK_SPD,
    ENDSEER_DASH_EXTEND_FRAMES,
    ENDSEER_DURATION_FRAMES,
    ENDSEER_FIRST_DELAY,
    ENDSEER_INTERVAL,
    ENDSEER_REVELATION_FIRST_DELAY,
    MORTUARY_CD_DELAY,
    MORTUARY_COOLDOWN,
    MORTUARY_HITMARK,
    PARTICLE_BONUS_CHANCE,
    PARTICLE_ICD_FRAMES,
    SKILL_CD_DELAY,
    SKILL_COOLDOWN,
)
from .mechanics import EXPIRY_KEYS, expire_status, record_rule, revealed
from .models import CynoInputs

PACTSWORN_MAP = {
    'skill': 'mortuary_rite',
    'normal_attack_1': 'pactsworn_normal_1',
    'normal_attack_2': 'pactsworn_normal_2',
    'normal_attack_3': 'pactsworn_normal_3',
    'normal_attack_4': 'pactsworn_normal_4',
    'normal_attack_5': 'pactsworn_normal_5',
    'charged_attack': 'pactsworn_charged',
    'low_plunge': 'pactsworn_low_plunge',
    'high_plunge': 'pactsworn_high_plunge',
    'plunge_collision': 'pactsworn_plunge_collision',
}

TALENT_CATEGORIES = {
    'mortuary_rite': 'skill',
    'pactsworn_normal_1': 'normal',
    'pactsworn_normal_2': 'normal',
    'pactsworn_normal_3': 'normal',
    'pactsworn_normal_4': 'normal',
    'pactsworn_normal_5': 'normal',
    'pactsworn_charged': 'normal',
    'pactsworn_low_plunge': 'normal',
    'pactsworn_high_plunge': 'normal',
    'pactsworn_plunge_collision': 'normal',
}


def normal_count_for(state):
    return 5 if state is not None and state.pactsworn else 4


def resolve_action(state, key):
    if state is not None and state.pactsworn:
        return PACTSWORN_MAP.get(key, key)
    return key


def coordinated_variant(state):
    return 'pactsworn' if state is not None and state.pactsworn else None


def sync_radiance(ctx):
    value = current_radiance(ctx)
    if ctx.state is not None and ctx.state.radiance != value:
        ctx.state.radiance = value


def prepare_inputs(ctx, execution):
    sync_radiance(ctx)
    if execution.actor != ctx.owner:
        return
    ctx.world.character_inputs[ctx.owner] = CynoInputs(battle_duration=True)
    key = getattr(execution.action, 'key', '')
    if key == 'dash' and ctx.state is not None and ctx.state.endseer and not ctx.state.endseer_extended:
        ctx.state.endseer_extended = True
        ctx.run_effects(ActionEffects(state_events=[
            StateEvent(source_id=ctx.owner, key='cyno.endseer', operation='extend',
                       duration=ENDSEER_DASH_EXTEND_FRAMES / 60),
        ]), 'endseer_dash')


def adjust_timing(ctx, key, previous, timing, origins):
    """末途真眼期间施放冥祭时，同帧追加 3 道渡荒之雷（非辉映星超导下共用渡荒之雷附着冷却）。"""
    if (key == 'mortuary_rite' and origins.get('hit_frames') == 'builtin'
            and ctx.state is not None and ctx.state.endseer and ctx.member.character.ascension >= 1):
        timing.hit_frames = [float(MORTUARY_HITMARK)] * (1 + A1_BOLT_COUNT)
        # gcsim 中突破一渡荒之雷用 ICDGroupCynoBolt（cyno.bolt），六命渡荒之雷用 ICDGroupDefault（cyno.c6_bolt），
        # 两者属于不同 ICD 组，互不共享附着计数。
        bolt_app = (
            AttachmentConfig(aura_units=0.0)
            if revealed(ctx.member) and ctx.state.radiance == 'stellar_conduct'
            else AttachmentConfig(aura_units=1.0, icd_frames=150.0, icd_hits=3, icd_group='cyno.bolt', blunt=False)
        )
        timing.hit_applications = {
            0: AttachmentConfig(aura_units=1.0, icd_frames=0, blunt=True),
            **{i: bolt_app for i in range(1, 1 + A1_BOLT_COUNT)},
        }


def attack_speed(ctx):
    """一命攻速：gcsim 只在普通攻击状态中生效，即在上一段普攻动画内开始的下一段普攻（首段不加速）。"""
    if (ctx.state is not None and ctx.state.c1_active and normal_attack_ongoing(ctx)
            and ctx.foreground.actor == ctx.owner):
        return C1_ATK_SPD / 100
    return 0


def battle_adapter():
    state_tracker = {'burst_src': 0}

    def trigger_endseer(ctx, src):
        if ctx.state is None or not ctx.state.pactsworn or src != state_tracker['burst_src']:
            return
        ctx.state.endseer = True
        ctx.state.endseer_extended = False
        ctx.run_effects(ActionEffects(state_events=[
            StateEvent(source_id=ctx.owner, key='cyno.endseer', operation='refresh',
                       duration=ENDSEER_DURATION_FRAMES / 60),
        ]), 'endseer')
        record_rule('a1', True, '进入末途真眼姿态')
        ctx.schedule(ctx.frame + ENDSEER_INTERVAL, lambda: trigger_endseer(ctx, src))

    def trigger_skill_cd(ctx):
        if not ctx.on_cooldown('skill'):
            ctx.start_cooldown('skill', int(SKILL_COOLDOWN * 60))
        if not ctx.on_cooldown('mortuary_rite'):
            ctx.start_cooldown('mortuary_rite', int(MORTUARY_COOLDOWN * 60))

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner or ctx.state is None:
            return
        key = getattr(execution.action, 'key', '')
        if key == 'burst':
            state_tracker['burst_src'] += 1
            src = state_tracker['burst_src']
            if ctx.member.character.ascension >= 1:
                ctx.schedule(ctx.frame + ENDSEER_FIRST_DELAY, lambda: trigger_endseer(ctx, src))
        elif key == 'skill':
            ctx.schedule(ctx.frame + SKILL_CD_DELAY, lambda: trigger_skill_cd(ctx))
            if revealed(ctx.member):
                state_tracker['burst_src'] += 1
                src = state_tracker['burst_src']
                if ctx.member.character.ascension >= 1:
                    ctx.schedule(ctx.frame + ENDSEER_REVELATION_FIRST_DELAY, lambda: trigger_endseer(ctx, src))
        elif key == 'mortuary_rite':
            ctx.schedule(ctx.frame + MORTUARY_CD_DELAY, lambda: trigger_skill_cd(ctx))

    def before_switch(ctx):
        if ctx.active_id != ctx.owner or ctx.state is None or not ctx.state.pactsworn:
            return
        ctx.state.pactsworn = False
        ctx.state.endseer = False
        ctx.state.endseer_extended = False
        ctx.state.c6_stacks = 0
        ctx.invalidate_state('cyno.pactsworn')
        ctx.invalidate_state('cyno.endseer')
        ctx.invalidate_state('cyno.c6')
        state_tracker['burst_src'] += 1
        record_rule('burst', True, '退场：启途誓使状态解除')

    def party_switch(ctx, previous, current):
        if previous != ctx.owner or ctx.state is None or not revealed(ctx.member) or not ctx.state.together_we_rise:
            return
        holder = next((i for i, m in enumerate(ctx.world.party) if m.character.id == current), None)
        ctx.state.together_we_rise_holder = holder

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key == 'skill':
            if ctx.ready('particles'):
                ctx.gate('particles', PARTICLE_ICD_FRAMES, inclusive=True)
                ctx.particles(3, 'electro')
        elif source.key in ('mortuary_rite', 'duststalker_bolt'):
            if ctx.ready('particles'):
                ctx.gate('particles', PARTICLE_ICD_FRAMES, inclusive=True)
                count = 2 if ctx.random() < PARTICLE_BONUS_CHANCE else 1
                ctx.particles(count, 'electro')

    def expire_state(ctx, key, target):
        name = key.removeprefix('cyno.')
        if not key.startswith('cyno.') or name not in EXPIRY_KEYS:
            return False
        expire_status(ctx.world, name)
        return True

    def followup_delay(ctx, followup, ordinal):
        return 0

    return BattleAdapter(
        normal_count=4,
        normal_count_for=normal_count_for,
        resolve_action=resolve_action,
        cooldown_keys={'mortuary_rite': 'mortuary_rite'},
        talent_categories=TALENT_CATEGORIES,
        coordinated_variant=coordinated_variant,
        prepare_inputs=prepare_inputs,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        before_switch=before_switch,
        party_switch=party_switch,
        resolved=resolved,
        attack_speed=attack_speed,
        followup_delay=followup_delay,
        expire_state=expire_state,
    )
