import { useEffect, useLayoutEffect, useState, type CSSProperties } from 'react';
import type { EngineStatus } from '../engine/client';
import { ELEMENT_COLORS, formatNumber, formatPercent, formatSeconds } from '../model/labels';
import { isShort } from '../model/energy';
import type { BattleSummary, Catalog, RunOptions, Team } from '../model/types';
import { Icon, NumberInput, Sticker, type StickerMood } from './ui';

interface Props {
  team: Team;
  options: RunOptions;
  catalog: Catalog | null;
  status: EngineStatus;
  running: boolean;
  result: BattleSummary | null;
  stale: boolean;
  runError: string | null;
  onRun: () => void;
  onTeam: (team: Team) => void;
  onOptions: (options: RunOptions) => void;
  onReport: () => void;
}

export function shareColor(id: number, catalog: Catalog | null, index: number): string {
  const element = catalog?.characters.find((c) => c.id === id)?.element;
  const base = element ? ELEMENT_COLORS[element].solid : '#8A8F9C';
  // 同元素的角色用深浅区分。
  return index % 2 ? `color-mix(in srgb, ${base} 45%, white)` : base;
}

function resistanceOf(team: Team): number | null {
  const value = team.enemy?.resistance ?? 10;
  return typeof value === 'number' ? value : null;
}

export function settingsSummary(team: Team, options: RunOptions): string {
  const resistance = resistanceOf(team);
  return [
    `敌人 ${team.enemy?.level ?? 110} 级`,
    resistance === null ? '分元素抗性' : `全抗 ${resistance}%`,
    options.damage_mode === 'expected' ? '期望伤害' : `随机暴击 · 种子 ${options.seed}`,
    ...(options.ignore_burst_energy ? ['爆发无视能量'] : []),
  ].join(' · ');
}

/**
 * 面板右上角的表情和主厨的一句话：出错、模拟中、引擎加载中、刚出的完整结果，以及空闲（还没模拟或结果过期）时的招呼。
 * 台词只是装饰（不读给屏幕阅读器），真正的状态和报错照常写在面板里。
 */
function chefReaction(status: EngineStatus, running: boolean, result: BattleSummary | null, stale: boolean, runError: string | null): { mood: StickerMood; line: string } {
  if (status.state === 'failed') return { mood: 'cooking', line: '点不着火，查查网络。' };
  if (runError) return { mood: 'cooking', line: '菜谱有问题，重写。' };
  if (running) return { mood: 'puzzled', line: '别催，火候要看准。' };
  if (status.state === 'loading') return { mood: 'relaxed', line: '先等我收拾好厨房。' };
  if (result && !stale) return result.completed ? { mood: 'happy', line: '嗯，还算合格。' } : { mood: 'cooking', line: '菜谱有问题，重写。' };
  return { mood: 'relaxed', line: result ? '配方改了，再做一次？' : '今天想做哪道菜？' };
}

/** 每个结果第一次出现时 DPS 从 0 滚到最终值；按结果记下开始时间，重新挂载（含开发模式的 StrictMode）时接着算，不会重播。 */
const countStarts = new WeakMap<object, number>();
const COUNT_MS = 700;

function useCountUp(value: number, source: object | null): number {
  const progress = () => {
    const start = source ? countStarts.get(source) : -Infinity;
    if (start === undefined) return 0;
    const t = Math.min(1, (performance.now() - start) / COUNT_MS);
    return 1 - (1 - t) ** 3;
  };
  const [shown, setShown] = useState(() => value * progress());
  useLayoutEffect(() => {
    if (source && !countStarts.has(source)) {
      countStarts.set(source, window.matchMedia('(prefers-reduced-motion: reduce)').matches ? -Infinity : performance.now());
    }
    let frame = 0;
    const tick = () => {
      const p = progress();
      setShown(value * p);
      if (p < 1) frame = requestAnimationFrame(tick);
    };
    tick();
    return () => cancelAnimationFrame(frame);
  }, [value, source]);
  return shown;
}

function useElapsed(active: boolean) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    if (!active) return;
    setSeconds(0);
    const started = performance.now();
    const timer = setInterval(() => setSeconds((performance.now() - started) / 1000), 200);
    return () => clearInterval(timer);
  }, [active]);
  return seconds;
}

export function RunPanel(props: Props) {
  const { team, options, catalog, status, running, result, stale, runError } = props;
  const [showSettings, setShowSettings] = useState(false);
  const elapsed = useElapsed(running);
  const resistance = resistanceOf(team);
  const loading = status.state === 'loading';
  const setEnemy = (patch: Record<string, number>) => props.onTeam({ ...team, enemy: { ...team.enemy, ...patch } });
  const chef = chefReaction(status, running, result, stale, runError);
  const shortBursts = (result?.burst_energy ?? []).filter(isShort);
  const dps = useCountUp(result?.dps ?? 0, result);

  return (
    <div className="card card-pad run-card ornate" style={{ '--namecard': `url(${import.meta.env.BASE_URL}icons/banner/escoffier-card.webp)` } as CSSProperties}>
      {/* 网格：小标题占上面一行，「模拟」和台词气泡并排在下面一行，表情跨两行靠右。 */}
      <div className="run-head">
        <div className="over">SERVICE · 第三步</div>
        <h2 className="section-title">模拟</h2>
        <div key={chef.line} className="chef-says" aria-hidden="true">{chef.line}</div>
        <div className="sticker-slot"><Sticker mood={chef.mood} /></div>
      </div>
      <button type="button" className="btn-primary" onClick={props.onRun} disabled={running || status.state !== 'ready'}>
        {running ? `模拟中… ${elapsed.toFixed(0)} 秒` : loading ? '引擎加载中…' : '开始模拟'}
      </button>

      {loading && (
        <div className="small muted" style={{ display: 'flex', flexDirection: 'column', gap: 8 }} role="status">
          <div className="progress"><div style={{ width: `${(status.step + 1) * 25}%` }} /></div>
          {status.text}
        </div>
      )}
      {status.state === 'failed' && (
        <div className="alert" role="alert">引擎没能启动：{status.error}。请检查网络后刷新页面。</div>
      )}
      {running && (
        <div className="progress indeterminate" aria-hidden="true"><div /></div>
      )}

      <div className="settings-line">
        <span style={{ flex: 1 }}>{settingsSummary(team, options)}</span>
        <button type="button" className="link-btn" aria-expanded={showSettings} onClick={() => setShowSettings(!showSettings)}>
          {showSettings ? '收起' : '调整'}
        </button>
      </div>
      {showSettings && (
        <div className="settings-grid">
          <label className="field">
            敌人等级
            <NumberInput value={team.enemy?.level ?? 110} integer min={1} max={200} onChange={(level) => setEnemy({ level })} />
          </label>
          <label className="field">
            全元素抗性 %
            <NumberInput value={resistance} min={-200} max={1000} placeholder="分元素" onChange={(value) => setEnemy({ resistance: value })} />
          </label>
          <label className="field" style={{ gridColumn: 'span 2' }}>
            伤害计算方式
            <select className="select" value={options.damage_mode} onChange={(e) => props.onOptions({ ...options, damage_mode: e.target.value as RunOptions['damage_mode'] })}>
              <option value="expected">期望伤害（结果稳定，适合对比配装）</option>
              <option value="sampled">随机暴击（更接近实战，每次略有不同）</option>
            </select>
          </label>
          {options.damage_mode === 'sampled' && (
            <label className="field" style={{ gridColumn: 'span 2' }}>
              随机种子（相同种子结果相同）
              <NumberInput value={options.seed} integer min={0} onChange={(seed) => props.onOptions({ ...options, seed })} />
            </label>
          )}
          <label className="check-line" style={{ gridColumn: 'span 2' }}>
            <input type="checkbox" checked={options.ignore_burst_energy ?? false} onChange={(e) => props.onOptions({ ...options, ignore_burst_energy: e.target.checked })} />
            爆发无视能量
          </label>
        </div>
      )}

      {runError && <div className="alert" role="alert">{runError}</div>}

      {result && (
        <div className={`result${stale ? ' stale' : ''}`} aria-live="polite">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span className="small muted" style={{ flex: 1 }}>每秒伤害 DPS</span>
            {stale ? <span className="badge badge-stale">已过期，重新模拟以更新</span> : result.completed && <span className="badge badge-ok">最新</span>}
          </div>
          <div className="big-number">{formatNumber(Math.round(dps))}</div>
          <div className="small muted" style={{ marginTop: -10 }}>
            总伤害 {formatNumber(result.total_damage)} · {formatSeconds(result.duration_frames)} · {result.rotations.length} 轮
          </div>
          {!result.completed && <div className="alert">{describeEngineError(result.error, result.names, catalog)}（已在手法里标出，上面的数字只算到停下的位置）</div>}
          {shortBursts.length > 0 && (
            <div className="small muted">
              {result.burst_energy!.length} 次开 Q 里有 <b className="burst-worst">{shortBursts.length} 次能量不够</b>，最多差 {formatNumber(Math.max(...shortBursts.map((b) => b.missing)), 1)} 点，明细在报告的「能量」页。
            </div>
          )}
          {result.total_damage > 0 && (
            <>
              <div className="share-bar" role="img" aria-label={result.characters.map((c) => `${c.name} ${formatPercent(c.share)}`).join('，')}>
                {result.characters.map((c, i) => <div key={c.id} style={{ width: `${c.share * 100}%`, background: shareColor(c.id, catalog, i) }} />)}
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {result.characters.map((c, i) => (
                  <div key={c.id} className="share-row">
                    <span className="swatch" style={{ background: shareColor(c.id, catalog, i) }} />
                    <span className="grow">{c.name}</span>
                    <span className="small muted">{formatNumber(c.damage / (result.duration_frames / 60))}/秒</span>
                    <b style={{ width: 52, textAlign: 'right' }}>{formatPercent(c.share)}</b>
                  </div>
                ))}
              </div>
            </>
          )}
          <button type="button" className="btn btn-outline-ink" onClick={props.onReport}>
            查看完整报告 <Icon name="right" size={14} />
          </button>
        </div>
      )}
    </div>
  );
}

const ACTION_NAMES: Record<string, string> = { skill: '战技', burst: '爆发', normal: '普攻', charged_attack: '重击', skill_hold: '长按战技' };

/** 把引擎的英文报错换成玩家看得懂的话；认不出的原样显示。 */
export function describeEngineError(error: string | null, names: Record<string, string>, catalog: Catalog | null): string {
  if (!error) return '模拟提前停下了。';
  const who = (key: string) => catalog?.characters.find((c) => c.key === key)?.name ?? names[key] ?? key;
  const action = (key: string) => ACTION_NAMES[key] ?? key;
  let match = /^(\w+)\.(\w+) cooldown: ready at frame (\d+)/.exec(error);
  if (match) return `${who(match[1])}的${action(match[2])}还在冷却，要到第 ${(Number(match[3]) / 60).toFixed(1)} 秒才能再放`;
  match = /^(\w+)\.(\w+): needs ([\d.]+) energy, has ([\d.]+)/.exec(error);
  if (match) return `${who(match[1])}的${action(match[2])}需要 ${match[3]} 点能量，当时只有 ${Number(match[4]).toFixed(1)} 点`;
  return `模拟停下了：${error}`;
}
