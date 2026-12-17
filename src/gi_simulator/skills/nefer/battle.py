"""奈芙尔的时间相关特例：战技两次充能、影舞重击转幻戏、蛇行时长与突破二产露、突破一诳言之核、产球与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills import lunar
from .definition import (
    A1_DECEIT_DURATION,
    A4_DEW_BASE_INTERVAL_FRAMES,
    A4_EM_STEP,
    A4_EM_THRESHOLD,
    A4_SPEED_MAX,
    A4_SPEED_PER_STEP,
    A4_WINDOW_SECONDS,
    C4_DEW_SPEED_BONUS,
    C6_EXTRA_HIT_OFFSET_FRAMES,
    PARTICLE_TWO_CHANCE,
    PHANTASM_DEW_COST,
    SKILL_CHARGES,
    SLITHER_DEFAULT_FRAMES,
    SLITHER_MAX_FRAMES,
)
from .mechanics import CHARGE_PARAMS, EXPIRY_KEYS, expire_in_place, veil_cap
from .models import NeferInputs

TALENT_CATEGORIES = {'phantasm': 'skill'}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _owner_index(ctx) -> int:
    return next(i for i, m in enumerate(ctx.world.party) if m.character.id == ctx.owner)


def battle_adapter():
    memory = {'lunar_bloom_end': -1, 'ctx': None}

    def initialize(ctx, supplied):
        memory['ctx'] = ctx

    def charges(ctx, key):
        return SKILL_CHARGES if key == 'skill' else 1

    def resolve_action(state, key):
        ctx = memory['ctx']
        has_dew = ctx is not None and ctx.reaction_context.dew >= PHANTASM_DEW_COST
        if (
            key == 'charged_attack'
            and state is not None
            and state.shadow_dance
            and state.phantasm_charges > 0
            and has_dew
        ):
            return 'phantasm'
        return key

    def adjust_timing(ctx, key, previous, timing, origins):
        if key == 'charged_attack':
            frames = ctx.action_params.get('frames', SLITHER_DEFAULT_FRAMES)
            if frames < 0 or frames > SLITHER_MAX_FRAMES:
                raise ValueError(f'Nefer charged_attack frames must be between 0 and {SLITHER_MAX_FRAMES}, got {frames}')
            if frames > 0:
                timing.duration_frames += float(frames)
                timing.hit_frames = [h + float(frames) for h in timing.hit_frames]
                timing.transition_frames = {k: v + float(frames) for k, v in timing.transition_frames.items()}
        elif key == 'phantasm' and _cons(ctx) >= 6:
            timing.hit_frames = [*timing.hit_frames, timing.hit_frames[-1] + C6_EXTRA_HIT_OFFSET_FRAMES]

    def sample_cast(ctx, execution):
        memory['ctx'] = ctx
        key = getattr(execution.action, 'key', '')
        state = ctx.state
        asc = ctx.member.character.ascension
        if key == 'skill':
            if asc >= 1 and lunar.moonsign_level(ctx.world) >= 2:
                ctx.deceive_dendro_cores(round(A1_DECEIT_DURATION * 60))
            return

        if key == 'phantasm':
            absorbed = ctx.absorb_seeds_of_deceit() if (asc >= 1 and lunar.moonsign_level(ctx.world) >= 2) else 0
            execution.inputs[ctx.owner] = ctx.world.character_inputs[ctx.owner] = NeferInputs(absorbed_seeds=absorbed)
            return

        if key == 'charged_attack':
            absorbed = ctx.absorb_seeds_of_deceit() if (asc >= 1 and lunar.moonsign_level(ctx.world) >= 2) else 0
            execution.inputs[ctx.owner] = ctx.world.character_inputs[ctx.owner] = NeferInputs(absorbed_seeds=absorbed)
            frames = execution.action.params.get('frames', SLITHER_DEFAULT_FRAMES)
            if state is not None and state.shadow_dance and asc >= 4 and frames > 0 and ctx.frame <= memory['lunar_bloom_end']:
                em = resolve_member_stats(ctx.world, _owner_index(ctx))['elemental_mastery']
                a4_bonus = min(A4_SPEED_MAX, max(0.0, em - A4_EM_THRESHOLD) / A4_EM_STEP * A4_SPEED_PER_STEP)
                c4_bonus = C4_DEW_SPEED_BONUS if _cons(ctx) >= 4 else 0.0
                interval = max(1, round(A4_DEW_BASE_INTERVAL_FRAMES / (1.0 + a4_bonus + c4_bonus)))
                t = interval
                while t <= frames:
                    ctx.schedule(
                        ctx.frame + t,
                        lambda: (
                            ctx.add_verdant_dew()
                            if (ctx.state is not None and ctx.state.shadow_dance and ctx.frame <= memory['lunar_bloom_end'])
                            else None
                        ),
                    )
                    t += interval

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key == 'skill' and ctx.ready('particles'):
            ctx.gate('particles', 1, inclusive=False)
            ctx.particles(2 if ctx.random() < PARTICLE_TWO_CHANCE else 3, 'dendro')
        elif source.key == 'phantasm_shade_1' and ctx.reaction_context.dew >= PHANTASM_DEW_COST:
            ctx.consume_verdant_dew(PHANTASM_DEW_COST)

    def on_event(ctx, event):
        memory['ctx'] = ctx
        if isinstance(event, ReactionEvent) and event.reaction == Reaction.LUNAR_BLOOM:
            memory['lunar_bloom_end'] = ctx.frame + round(A4_WINDOW_SECONDS * 60)

    def state_event(ctx, event):
        if event.key != 'nefer.veil':
            return False
        stacks = ctx.stacks('veil')
        if event.operation == 'clear':
            stacks.clear()
            return True
        if event.operation in ('activate', 'refresh'):
            cap = veil_cap(ctx.member)
            duration = round((event.duration or 0.0) * 60)
            for _ in range(int(event.amount or 1)):
                token = object()
                stacks.append(token)
                if len(stacks) > cap:
                    stacks.pop(0)
                def expire_stack(token=token):
                    if token not in stacks:
                        return
                    stacks.remove(token)
                    ctx.state.veil_stacks = len(stacks)
                    ctx.log('state_expire', key='nefer.veil', remaining=ctx.state.veil_stacks)
                ctx.schedule(ctx.frame + duration, expire_stack, priority=0)
            return True
        return False

    def expire_state(ctx, key, target):
        name = key.removeprefix('nefer.')
        if not key.startswith('nefer.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=4,
        talent_categories=TALENT_CATEGORIES,
        action_params={'charged_attack': CHARGE_PARAMS},
        initialize=initialize,
        charges=charges,
        resolve_action=resolve_action,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        on_event=on_event,
        state_event=state_event,
        expire_state=expire_state,
    )
