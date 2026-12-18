"""达达利亚的时间相关特例：远程 / 近战动作映射、冲刺 / 行走后的战技帧、近战状态冷却、断流追加攻击、四命与产球。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import PLAIN_WALK, load_battle_timings
from gi_simulator.models.constellations import constellation_level
from .definition import DEFINITION, RIPTIDE_HIT_DELAY, PARTICLE_GATE_FRAMES, C4_FRAMES
from .mechanics import EXPIRY_KEYS, RIPTIDE_ATTACKS, exit_melee, expire_in_place, record_rule, skill_cooldown_frames

# gcsim：从普通状态再次施放战技回到远程状态，冷却在 11 帧后开始；冲刺 / 行走中施放、退场或到期时立即开始。
EXIT_COOLDOWN_DELAY = 11
MELEE_KEYS = {**{f'normal_attack_{i}': f'melee_normal_attack_{i}' for i in range(1, 7)},
              'charged_attack': 'melee_charged_attack', 'skill': 'skill_exit', 'burst': 'burst_melee'}
TALENT_CATEGORIES = {'aimed_shot': 'normal', 'melee_charged_attack': 'normal', 'skill_exit': 'skill',
                     'burst_melee': 'burst', **{f'melee_normal_attack_{i}': 'normal' for i in range(1, 7)}}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def resolve_action(state, key):
    """近战状态：普攻 / 重击为水元素斩击，战技回到远程状态，爆发为尽灭水光。"""
    if state is None or not state.melee:
        return key
    return MELEE_KEYS.get(key, key)


def coordinated_variant(state):
    return 'melee' if state is not None and state.melee else None


def _moving(ctx):
    """gcsim 的冲刺 / 行走状态：上一个前台动作是达达利亚的冲刺或行走，且其动画尚未结束。"""
    current = ctx.foreground
    if current is None or current.actor != ctx.owner or ctx.frame >= current.end:
        return None
    if current.key == 'dash':
        return 'dash'
    return 'walk' if PLAIN_WALK.fullmatch(current.key) else None


def battle_adapter():
    melee = {'start': None, 'exit_delay': EXIT_COOLDOWN_DELAY}

    def adjust_timing(ctx, key, previous, timing, origins):
        """冲刺 / 行走中施放战技：改用 gcsim 对应状态的帧数（命中更早），冷却立即开始。"""
        if key not in ('skill', 'skill_exit'):
            return
        moving = _moving(ctx)
        melee['exit_delay'] = EXIT_COOLDOWN_DELAY if moving is None else 0
        if moving is None or origins.get('duration_frames') != 'builtin':
            return
        variant = load_battle_timings().actions[f'tartaglia.{key}_{moving}']
        timing.duration_frames = variant.duration_frames
        timing.transition_frames = dict(variant.transition_frames)
        timing.hit_frames = list(variant.hit_frames)
        if timing.cooldown_start_frame is not None:
            timing.cooldown_start_frame = variant.cooldown_start_frame

    def set_cooldown(ctx, delay, *, timeout=False):
        """回到远程状态时按近战持续时间设置战技冷却；六命施放过尽灭水光时改为清除冷却（gcsim）。"""
        elapsed = ctx.frame - melee['start']
        melee['start'] = None
        if ctx.state.melee_burst:
            ctx.reset_cooldown('skill')
            return
        frames = skill_cooldown_frames(elapsed, _cons(ctx), timeout=timeout)
        ctx.cooldown('skill', ctx.frame + delay + frames)
        ctx.log('cooldown', action='skill', ready_frame=ctx.frame + delay + frames, melee_frames=elapsed)

    def sample_cast(ctx, execution):
        """进入近战状态时记录施放帧；再次施放战技时（mechanics 随后离开近战状态）设置冷却。"""
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            melee['start'] = ctx.frame
        elif key == 'skill_exit' and ctx.state.melee:
            set_cooldown(ctx, melee['exit_delay'])

    def leave(ctx, **cooldown):
        set_cooldown(ctx, 0, **cooldown)
        exit_melee(ctx.state)

    def state_event(ctx, event):
        """断流新施加时开始四命计时；其余状态交给通用到期。"""
        if event.key == 'tartaglia.riptide' and event.operation == 'activate' and _cons(ctx) >= 4:
            start_c4(ctx)
        return False

    def start_c4(ctx):
        """四命：从新施加断流起每 234 帧触发一次（gcsim），断流消失后停止；再次新施加时重新计时。"""
        version = ctx.version('c4')

        def tick():
            if not ctx.current('c4', version) or not ctx.state.riptide:
                return
            ctx.start_action(DEFINITION.action('c4_slash' if ctx.state.melee else 'c4_flash', 10, 'final'))
            ctx.schedule(ctx.frame + C4_FRAMES, tick)
        ctx.schedule(ctx.frame + C4_FRAMES, tick)

    def expire_state(ctx, key, target):
        name = key.removeprefix('tartaglia.')
        if not key.startswith('tartaglia.') or name not in EXPIRY_KEYS:
            return False
        if name == 'melee':
            if ctx.state.melee:
                leave(ctx, timeout=True)
                record_rule('melee_timeout', True, '近战状态持续 30 秒，回到远程状态')
        else:
            expire_in_place(ctx.world, name)
        return True

    def before_switch(ctx):
        """退场时结束近战状态，冷却立即开始（gcsim 先重置再按持续时间设置）。"""
        if ctx.state is not None and ctx.state.melee and ctx.active_id == ctx.owner:
            leave(ctx)
            ctx.invalidate_state('tartaglia.melee')

    def on_enemy_defeat(ctx, killer):
        """二命：击败处于断流的敌人时，达达利亚回复 4 点元素能量。"""
        from gi_simulator.models.constellations import constellation_level
        state = ctx.state
        if (killer == ctx.owner and state is not None and state.riptide
                and constellation_level(ctx.member.character, ctx.member.constellation) >= 2):
            ctx.grant_energy(4, 'tartaglia_c2')

    def resolved(ctx, execution, skill):
        """断流·闪 / 斩每次命中产 1 个水元素微粒，3 秒一次（gcsim）。"""
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key not in ('riptide_flash', 'riptide_slash'):
            return
        if ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
            ctx.particles(1, 'hydro')

    def followup_delay(ctx, followup, ordinal):
        source = followup.skill.source
        return RIPTIDE_HIT_DELAY if source is not None and source.key in RIPTIDE_ATTACKS else None

    return BattleAdapter(normal_count=6, resolve_action=resolve_action, coordinated_variant=coordinated_variant,
                         adjust_timing=adjust_timing, sample_cast=sample_cast, state_event=state_event,
                         expire_state=expire_state, before_switch=before_switch, resolved=resolved,
                         on_enemy_defeat=on_enemy_defeat,
                         followup_delay=followup_delay, cooldown_keys={'skill_exit': 'skill'},
                         talent_categories=TALENT_CATEGORIES)
