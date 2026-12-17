"""艾梅莉埃的时间相关特例（参考 gcsim）：柔灯之匣的攻击 / 燃烧产香韵 / 萃集节奏与品阶回落、灵息之刺、三阶的香露落点
与放回、产球限频、六命限频、突破四按命中前的燃烧状态判定，以及一命对燃烧状态敌人造成草元素伤害的触发。"""
from enka.enums.gi import Element
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from .definition import (DEFINITION, SCENT_INTERVAL, RESET_SECONDS, BURST_TICK_SECONDS, BURST_MARK_SECONDS,
                         C4_EXTENSION, C4_MARK_REDUCTION, C6_INTERVAL, CASE_ATTACK_INTERVAL, CASE_CHECK_INTERVAL,
                         BURST_RETURN_FRAMES, PARTICLE_GATE_FRAMES, PARTICLE_COUNT,
                         random_drop_hit_chance)
from .mechanics import (BURST_TICK, EXPIRY_KEYS, c1_scent, collect_scents, end_burst_case, expire_case,
                        expire_in_place, generate_scent, return_case)
from .models import EmilieHitInputs, EmilieInputs

CASE_KEYS = ('case_level1', 'case_level2', 'case_level3')
RESET_FRAMES = RESET_SECONDS * 60
SCENT_GATE_FRAMES = SCENT_INTERVAL * 60
BURST_TICK_FRAMES = round(BURST_TICK_SECONDS * 60)


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _frames(seconds):
    return round(seconds * 60)


def battle_adapter():
    # gcsim 的状态在到期帧仍有效（FindCheckExpiry：expiry < F 才失效），以下计时都按「超过到期帧」判定。
    case = {'reset_until': -1, 'scent_cd_until': -1, 'mark_until': -1}
    misses = set()
    chance = random_drop_hit_chance()

    def burning(ctx):
        return 'burning' in ctx.absorbable_elements

    def collect(ctx):
        if collect_scents(ctx.state, ctx.member, ctx.frame > case['reset_until']):
            ctx.start_action('cleardew')

    def start_case(ctx):
        """一阶 / 二阶柔灯之匣（gcsim spawnLumidouceCase）：每 1.5 秒攻击（随后立即萃集），每 0.5 秒先检查燃烧再萃集。"""
        version = ctx.version('case')
        end = ctx.frame + _frames(DEFINITION.named_parameter('case_duration', 1))

        def active():
            return ctx.current('case', version) and ctx.frame <= end

        def attack():
            if not active():
                return
            ctx.start_action('case_attack' if ctx.state.case_level == 1 else 'case_attack_2')
            collect(ctx)
            ctx.schedule(ctx.frame + CASE_ATTACK_INTERVAL, attack)

        def check_burning():
            if not active():
                return
            if ctx.frame > case['scent_cd_until'] and burning(ctx):
                generate_scent(ctx.state, '敌人处于燃烧状态')
                case['scent_cd_until'] = ctx.frame + SCENT_GATE_FRAMES
                case['reset_until'] = ctx.frame + RESET_FRAMES
            ctx.schedule(ctx.frame + CASE_CHECK_INTERVAL, check_burning)

        def check_collect():
            if not active():
                return
            collect(ctx)
            ctx.schedule(ctx.frame + CASE_CHECK_INTERVAL, check_collect)

        def expire():
            if ctx.current('case', version):
                expire_case(ctx.state)
        ctx.schedule(ctx.frame + CASE_ATTACK_INTERVAL, attack)
        ctx.schedule(ctx.frame + CASE_CHECK_INTERVAL, check_burning)
        ctx.schedule(ctx.frame + CASE_CHECK_INTERVAL, check_collect)
        ctx.schedule(end + 1, expire)

    def start_burst_case(ctx, execution):
        """三阶：每 0.3 秒降下香露；敌人未被选定时命中并选定（0.7 秒，四命 0.4 秒），否则落在随机位置。"""
        c4 = _cons(ctx) >= 4
        version = ctx.version('case')
        end = ctx.frame + _frames(DEFINITION.named_parameter('burst_case_duration', 1) + (C4_EXTENSION if c4 else 0))
        mark = _frames(BURST_MARK_SECONDS - (C4_MARK_REDUCTION if c4 else 0))
        case['reset_until'] = ctx.frame + RESET_FRAMES

        def tick():
            if not ctx.current('case', version) or ctx.frame > end:
                return
            if ctx.frame > case['mark_until']:
                case['mark_until'], hit = ctx.frame + mark, True
            else:
                hit = ctx.random() < chance
            started = ctx.start_action(BURST_TICK)
            if not hit:
                misses.add(id(started))
            ctx.schedule(ctx.frame + BURST_TICK_FRAMES, tick)

        def finish():
            if ctx.current('case', version):
                end_burst_case(ctx.state)

        def put_back():
            return_case(ctx.state)
            start_case(ctx)
        ctx.schedule(ctx.frame + BURST_TICK_FRAMES, tick)
        ctx.schedule(end + 1, finish)
        ctx.schedule(execution.start + BURST_RETURN_FRAMES + (_frames(C4_EXTENSION) if c4 else 0), put_back)

    def prepare_inputs(ctx, execution):
        if execution.actor == ctx.owner and getattr(execution.action, 'key', '') in ('skill', 'burst'):
            ctx.world.character_inputs[ctx.owner] = EmilieInputs(trace_ready=ctx.ready('c6'))

    def sample_cast(ctx, execution):
        """在创造时刻（战技第 16 帧、爆发第 96 帧，即 effect_frame）安排柔灯之匣；早于 build_effects 的状态变化。"""
        key = getattr(execution.action, 'key', '')
        if execution.actor != ctx.owner or execution.background:
            return
        if key == 'skill':
            if ctx.ready('arkhe'):
                ctx.gate('arkhe', _frames(DEFINITION.named_parameter('spiritbreath_interval', 1)), inclusive=True)
                # 灵息之刺在战技施放后 62 帧命中：此刻（第 16 帧）启动，timings 的命中帧为 62 - 16。
                ctx.schedule(ctx.frame, lambda: ctx.start_action('spiritbreath'))
            case['reset_until'] = ctx.frame + RESET_FRAMES
            if ctx.state.case_level != 3:
                start_case(ctx)
        elif key == 'burst':
            start_burst_case(ctx, execution)

    def prepare_hit(ctx, execution, context):
        if execution.actor != ctx.owner:
            return
        if id(execution) in misses:
            misses.discard(id(execution))
            context.hit = False
        # 突破四：gcsim 在本次攻击的元素反应之前判定燃烧状态。
        context.character_inputs[ctx.owner] = EmilieHitInputs(target_burning=burning(ctx))

    def resolved(ctx, execution, skill):
        source = skill.source
        if (source is None or source.character_id != ctx.owner or source.key not in CASE_KEYS
                or not ctx.ready('particles')):
            return
        ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(PARTICLE_COUNT, 'dendro')

    def observe_hit(ctx, execution, skill):
        """一命：队伍中的角色对燃烧状态的敌人造成草元素伤害时产生香韵（命中前的状态，结算后仍在燃烧）。"""
        if skill.element != Element.DENDRO or _cons(ctx) < 1 or not burning(ctx):
            return
        effects = ActionEffects()
        c1_scent(ctx.world, effects, '对燃烧状态的敌人造成草元素伤害')
        for event in effects.state_events:
            ctx.state_event(event)

    def state_event(ctx, event):
        if event.key == 'emilie.trace' and event.operation == 'refresh':
            ctx.gate('c6', _frames(C6_INTERVAL), inclusive=True)
        return False

    def expire_state(ctx, key, target):
        name = key.removeprefix('emilie.')
        if not key.startswith('emilie.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(normal_count=4, prepare_inputs=prepare_inputs, sample_cast=sample_cast,
                         prepare_hit=prepare_hit, resolved=resolved, observe_hit=observe_hit,
                         state_event=state_event, expire_state=expire_state)
