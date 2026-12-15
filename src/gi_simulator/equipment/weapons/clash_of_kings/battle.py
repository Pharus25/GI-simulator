"""群王局戏：「棋中法度」持续/延长、可延长标记及 12 秒冷却的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BUFF_FRAMES, BUFF_KEY, EXTEND_FRAMES, EXT_FRAMES, EXT_KEY, ICD_FRAMES, ICD_KEY
from .mechanics import expire_in_place


class _ClashOfKingsAdapter(BattleAdapter):
    def __init__(self):
        super().__init__(state_event=self._state_event)
        self._buff_expiry = None

    def _schedule_window(self, ctx, key, frames):
        if key == BUFF_KEY:
            self._buff_expiry = ctx.frame + frames + 1
            expiry = self._buff_expiry
        else:
            expiry = ctx.frame + frames + 1
        version = ctx.version(key)

        def on_expire(ver=version, target_key=key):
            if not ctx.current(target_key, ver):
                return
            if target_key == BUFF_KEY:
                self._buff_expiry = None
            expire_in_place(ctx.equipment_state(), target_key)
            ctx.log('state_expire', key=target_key)

        # gcsim Expiry() < f：第 N 帧仍生效，第 N+1 帧失效。
        ctx.schedule(expiry, on_expire, priority=0)

    def _state_event(self, ctx, event):
        key = event.key
        if key not in (BUFF_KEY, EXT_KEY, ICD_KEY):
            return False
        if event.operation == 'clear':
            ctx.version(key)
            if key == BUFF_KEY:
                self._buff_expiry = None
            return True
        if key == BUFF_KEY:
            if event.operation == 'refresh':
                self._schedule_window(ctx, BUFF_KEY, BUFF_FRAMES)
                return True
            if event.operation == 'extend':
                if self._buff_expiry is None:
                    return True
                self._buff_expiry += EXTEND_FRAMES
                version = ctx.version(BUFF_KEY)

                def on_expire(ver=version):
                    if not ctx.current(BUFF_KEY, ver):
                        return
                    self._buff_expiry = None
                    expire_in_place(ctx.equipment_state(), BUFF_KEY)
                    ctx.log('state_expire', key=BUFF_KEY)

                ctx.schedule(self._buff_expiry, on_expire, priority=0)
                return True
            return False
        frames = EXT_FRAMES if key == EXT_KEY else ICD_FRAMES
        self._schedule_window(ctx, key, frames)
        return True


def battle_adapter():
    return _ClashOfKingsAdapter()
