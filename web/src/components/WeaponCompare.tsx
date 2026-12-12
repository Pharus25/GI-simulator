import { useEffect, useMemo, useRef, useState } from 'react';
import { engine, EngineInputError } from '../engine/client';
import {
  briefFromSummary, compareRequest, defaultRefinement, estimateWeaponMs, hasRepeatedRotation, rankRows, requestKey, weaponCandidates,
  type BriefResult, type CompareRow, type RunRequest,
} from '../model/compare';
import { formatNumber, formatPercent } from '../model/labels';
import type { BattleSummary, Catalog } from '../model/types';
import { describeEngineError } from './RunPanel';
import { ELEMENT_COLORS } from '../model/labels';
import { GameIcon } from './ui';

// 结果按「完整引擎输入」缓存，离开报告再回来、或者换个角色再比，都不用重跑已经算过的。
const cache = new Map<string, BriefResult>();
const failures = new Map<string, string>();
// 每把武器实测的平均耗时，按当前武器那一次的完整输入记（手法、模式不同，耗时也不同）。
// 还没测过时，按主模拟的耗时估。
const timing = new Map<string, { averageMs: number; measured: number }>();

interface Props {
  result: BattleSummary;
  request: RunRequest;
  /** 主模拟的耗时（毫秒）；不知道时为空。 */
  mainMs: number | null;
  catalog: Catalog | null;
}

const RARITIES = [5, 4, 3];

export function WeaponCompare({ result, request, mainMs, catalog }: Props) {
  const party = request.team.party;
  const charId = (key: string) => catalog?.characters.find((c) => c.key === key)?.id;
  const nameOf = (key: string) => catalog?.characters.find((c) => c.key === key)?.name ?? key;
  // 默认看伤害最高的角色。
  const [index, setIndex] = useState(() => {
    const top = result.characters[0]?.id;
    const found = party.findIndex((m) => charId(m.character.id) === top);
    return found >= 0 ? found : 0;
  });
  const [rarities, setRarities] = useState<number[]>([5, 4]);
  const [refinement, setRefinement] = useState<{ high: number; low: number }>({ high: defaultRefinement(5), low: defaultRefinement(4) });
  const [excluded, setExcluded] = useState<Set<string>>(() => new Set());
  const [sortBy, setSortBy] = useState<'self' | 'team'>('self');
  const [quick, setQuick] = useState(false);
  // 候选里的西风、祭礼是否必定触发；没动过时跟随当前武器的设置。
  const [alwaysChoice, setAlwaysChoice] = useState<boolean | null>(null);
  const [progress, setProgress] = useState<{ done: number; total: number } | null>(null);
  const [, setVersion] = useState(0);
  const runId = useRef(0);

  useEffect(() => () => { runId.current += 1; }, []);

  // 手法里没有整套重复的循环时，「只跑一轮」和完整跑是一回事，不显示这个选项。
  const repeated = hasRepeatedRotation(request.sequence);
  const singlePass = quick && repeated;

  // 主模拟本来就是期望伤害时，它就是当前武器完整跑的结果。
  const baseKey = requestKey(compareRequest(request, index, null));
  if (result.damage_mode === 'expected' && !cache.has(baseKey)) cache.set(baseKey, briefFromSummary(result));

  const member = party[index];
  const characterKey = member.character.id;
  const characterId = charId(characterKey) ?? -1;
  const current = member.weapon;
  const candidates = useMemo(() => (catalog ? weaponCandidates(catalog, characterKey) : []), [catalog, characterKey]);
  const weaponInfo = (key: string) => catalog?.weapons.find((w) => w.key === key);
  const offered = candidates.filter((w) => w.key !== current?.key && rarities.includes(w.rarity >= 4 ? w.rarity : 3));
  const chosen = offered.filter((w) => !excluded.has(w.key));

  const always = alwaysChoice ?? current?.always_proc ?? false;

  const jobs = [
    { row: { key: current?.key ?? '', refinement: current?.refinement ?? 1, alwaysProc: current?.always_proc, current: true }, request: compareRequest(request, index, null, singlePass) },
    ...chosen.map((w) => {
      const r = w.rarity >= 5 ? refinement.high : refinement.low;
      const alwaysProc = always && w.always_proc === true;
      return { row: { key: w.key, refinement: r, alwaysProc, current: false }, request: compareRequest(request, index, { key: w.key, refinement: r, always_proc: alwaysProc }, singlePass) };
    }),
  ].map((job) => ({ ...job, key: requestKey(job.request) }));
  const rows: CompareRow[] = jobs.map((job) => ({ ...job.row, result: cache.get(job.key), failure: failures.get(job.key) }));
  const missing = jobs.filter((job) => !cache.has(job.key) && !failures.has(job.key));
  const timingKey = jobs[0].key;
  const clock = timing.get(timingKey) ?? { averageMs: estimateWeaponMs(mainMs, request.sequence, singlePass), measured: 0 };
  const ranked = rankRows(rows, characterId, sortBy);
  const maxTotal = Math.max(1, ...ranked.map((r) => r.team ?? 0));
  const order = party.map((m) => charId(m.character.id) ?? -1);
  const colors = partyColors(order, catalog);
  const running = progress !== null;

  const start = async () => {
    const id = ++runId.current;
    const queue = missing;
    setProgress({ done: 0, total: queue.length });
    for (const [i, job] of queue.entries()) {
      if (runId.current !== id) return;
      const began = performance.now();
      try {
        cache.set(job.key, await engine.brief(job.request));
        const spent = performance.now() - began;
        const seen = timing.get(timingKey);
        timing.set(timingKey, seen ? { averageMs: (seen.averageMs * seen.measured + spent) / (seen.measured + 1), measured: seen.measured + 1 } : { averageMs: spent, measured: 1 });
      } catch (error) {
        failures.set(job.key, error instanceof EngineInputError ? `配置没有通过检查：${error.message}` : `引擎出错了：${(error as Error).message}`);
      }
      if (runId.current !== id) return;
      setProgress({ done: i + 1, total: queue.length });
      setVersion((v) => v + 1);
    }
    setProgress(null);
  };
  const stop = () => { runId.current += 1; setProgress(null); };

  const toggleRarity = (r: number) => setRarities((list) => (list.includes(r) ? list.filter((x) => x !== r) : [...list, r]));
  const toggleWeapon = (key: string) => setExcluded((set) => {
    const next = new Set(set);
    if (next.has(key)) next.delete(key); else next.add(key);
    return next;
  });
  const left = running ? progress.total - progress.done : missing.length;
  const seconds = Math.max(1, Math.round((left * clock.averageMs) / 1000));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
      <section className="card card-pad">
        <h2 className="serif" style={{ margin: '0 0 4px', fontSize: 19, fontWeight: 600 }}>换一把武器会怎样</h2>
        <div className="small muted" style={{ marginBottom: 18 }}>
          只换所选角色的武器，队伍、圣遗物和手法都不变；统一按期望伤害计算。圣遗物主词条不会跟着武器重新搭配，手法也不会因为武器特效改写。
        </div>

        <div className="compare-controls">
          <div className="field">
            角色
            <div className="seg" role="group" aria-label="对比哪个角色">
              {party.map((m, i) => (
                <button key={m.character.id} type="button" aria-pressed={i === index} disabled={running} onClick={() => { setIndex(i); setExcluded(new Set()); setAlwaysChoice(null); }}>{nameOf(m.character.id)}</button>
              ))}
            </div>
          </div>
          <div className="field">
            星级
            <div className="seg" role="group" aria-label="候选武器星级">
              {RARITIES.map((r) => (
                <button key={r} type="button" aria-pressed={rarities.includes(r)} disabled={running} onClick={() => toggleRarity(r)}>{r === 3 ? '3★及以下' : `${r}★`}</button>
              ))}
            </div>
          </div>
          <div className="field">
            5★ 精炼
            <div className="seg" role="group" aria-label="5 星武器精炼">
              {[1, 2, 3, 4, 5].map((r) => (
                <button key={r} type="button" aria-pressed={refinement.high === r} disabled={running} onClick={() => setRefinement({ ...refinement, high: r })}>{r}</button>
              ))}
            </div>
          </div>
          <div className="field">
            4★及以下精炼
            <div className="seg" role="group" aria-label="4 星及以下武器精炼">
              {[1, 2, 3, 4, 5].map((r) => (
                <button key={r} type="button" aria-pressed={refinement.low === r} disabled={running} onClick={() => setRefinement({ ...refinement, low: r })}>{r}</button>
              ))}
            </div>
          </div>
          {offered.some((w) => w.always_proc) && (
            <div className="field">
              西风、祭礼系列
              <div className="seg" role="group" aria-label="候选的西风、祭礼系列怎么触发">
                <button type="button" aria-pressed={!always} disabled={running} onClick={() => setAlwaysChoice(false)}>按概率触发</button>
                <button type="button" aria-pressed={always} disabled={running} onClick={() => setAlwaysChoice(true)}>必定触发</button>
              </div>
            </div>
          )}
          {repeated && (
            <div className="field">
              循环
              <div className="seg" role="group" aria-label="循环次数">
                <button type="button" aria-pressed={!quick} disabled={running} onClick={() => setQuick(false)}>按手法完整跑</button>
                <button type="button" aria-pressed={quick} disabled={running} onClick={() => setQuick(true)}>每个循环只跑一次</button>
              </div>
            </div>
          )}
        </div>

        {singlePass && (
          <div className="small compare-note" role="note">
            只跑一轮更快，但开场全队满能量、叠层从零开始：充能类武器（如西风、祭礼）的价值体现不出来，充能不够、第二轮会断的武器也看不出问题，需要叠层的武器会偏低。适合先粗筛，定夺前请按手法完整跑一遍。
          </div>
        )}

        <div className="compare-weapons" role="group" aria-label="候选武器">
          {offered.map((w) => (
            <button key={w.key} type="button" className="compare-weapon" aria-pressed={!excluded.has(w.key)} disabled={running} onClick={() => toggleWeapon(w.key)}>
              <GameIcon kind="weapon" itemKey={w.key} rarity={w.rarity} size={22} />
              {w.name}
            </button>
          ))}
          {offered.length === 0 && <span className="small muted">这个星级里没有其他可选的武器。</span>}
        </div>
        {offered.length > 0 && (
          <div className="small muted" style={{ marginTop: 6 }}>
            已选 {chosen.length} / {offered.length} 把 ·{' '}
            <button type="button" className="link-btn" disabled={running} onClick={() => setExcluded(new Set())}>全选</button>
            <button type="button" className="link-btn" disabled={running} onClick={() => setExcluded(new Set(offered.map((w) => w.key)))}>全不选</button>
          </div>
        )}

        <div className="compare-run">
          {running ? (
            <>
              <button type="button" className="btn" onClick={stop}>停止</button>
              <span className="small muted" role="status">正在计算第 {Math.min(progress.done + 1, progress.total)} / {progress.total} 把，大约还要 {seconds} 秒</span>
            </>
          ) : (
            <>
              <button type="button" className="btn btn-outline-ink" style={{ width: 'auto', padding: '0 22px' }} disabled={missing.length === 0} onClick={start}>
                {missing.length ? `开始对比（${missing.length} 把）` : '都算好了'}
              </button>
              {missing.length > 0 && <span className="small muted">大约需要 {seconds} 秒，算完一把就会出现在下面，可以随时停止。</span>}
            </>
          )}
        </div>
      </section>

      <section className="card" style={{ padding: '8px 0' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, padding: '10px 20px', alignItems: 'center' }}>
          <span className="small muted" style={{ flex: 1, minWidth: 220 }}>
            变化都和当前武器比。输出位看自身伤害；辅助武器看队伍总伤，右边的条能看出加成落在了谁身上。
          </span>
          <div className="seg" role="group" aria-label="排序">
            <button type="button" aria-pressed={sortBy === 'self'} onClick={() => setSortBy('self')}>按{nameOf(characterKey)}伤害</button>
            <button type="button" aria-pressed={sortBy === 'team'} onClick={() => setSortBy('team')}>按队伍总伤</button>
          </div>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table className="panels compare-table">
            <thead>
              <tr>
                <th>武器</th>
                <th>{nameOf(characterKey)}伤害</th>
                <th>变化</th>
                <th>队伍总伤</th>
                <th>变化</th>
                <th className="hide-sm">伤害构成</th>
              </tr>
            </thead>
            <tbody>
              {ranked.map((row) => {
                const info = weaponInfo(row.key);
                const stopped = row.result && !row.result.completed;
                return (
                  <tr key={row.key} className={row.current ? 'compare-current' : undefined}>
                    <td>
                      <span className="compare-name">
                        <GameIcon kind="weapon" itemKey={row.key || undefined} rarity={info?.rarity} size={26} />
                        <span>
                          <b>{info?.name ?? (row.key || '未装备武器')}</b>
                          <span className="small muted"> · 精炼 {row.refinement}{row.alwaysProc && ' · 必定触发'}</span>
                          {row.current && <span className="badge badge-stale" style={{ marginLeft: 8 }}>当前</span>}
                          {stopped && <div className="small" style={{ color: 'var(--danger)', whiteSpace: 'normal' }}>{describeEngineError(row.result!.error, result.names, catalog)}，循环没跑完</div>}
                          {row.failure && <div className="small" style={{ color: 'var(--danger)', whiteSpace: 'normal' }}>{row.failure}</div>}
                        </span>
                      </span>
                    </td>
                    <td>{row.self === null ? <span className="muted">—</span> : formatNumber(row.self)}</td>
                    <td><Delta value={row.selfDelta} current={row.current} /></td>
                    <td>{row.team === null ? <span className="muted">—</span> : formatNumber(row.team)}</td>
                    <td><Delta value={row.teamDelta} current={row.current} /></td>
                    <td className="hide-sm" style={{ width: '30%', minWidth: 160 }}>
                      {row.result ? (
                        <div className="bar-track compare-stack" style={{ width: `${(row.result.total_damage / maxTotal) * 100}%` }} title={order.map((id) => `${result.names[String(id)] ?? id} ${formatNumber(row.result!.characters[String(id)] ?? 0)}`).join('\n')}>
                          {order.map((id) => {
                            const amount = row.result!.characters[String(id)] ?? 0;
                            return amount > 0 ? <div key={id} style={{ width: `${(amount / row.result!.total_damage) * 100}%`, background: colors.get(id) }} /> : null;
                          })}
                        </div>
                      ) : (
                        <span className="small muted">{running ? '排队中' : '未计算'}</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="compare-legend small muted">
          {order.map((id) => (
            <span key={id}><i style={{ background: colors.get(id) }} />{result.names[String(id)] ?? id}</span>
          ))}
        </div>
      </section>
    </div>
  );
}

/** 构成条的颜色：按元素取色，同元素的第二、三个角色依次调浅、调深，四人同元素也分得开。 */
function partyColors(ids: number[], catalog: Catalog | null): Map<number, string> {
  const seen = new Map<string, number>();
  return new Map(ids.map((id) => {
    const element = catalog?.characters.find((c) => c.id === id)?.element;
    const base = element ? ELEMENT_COLORS[element].solid : '#8A8F9C';
    const shade = seen.get(base) ?? 0;
    seen.set(base, shade + 1);
    const color = [base, `color-mix(in srgb, ${base} 45%, white)`, `color-mix(in srgb, ${base} 60%, black)`, `color-mix(in srgb, ${base} 20%, white)`][shade % 4];
    return [id, color];
  }));
}

function Delta({ value, current }: { value: number | null; current: boolean }) {
  if (current) return <span className="muted">基准</span>;
  if (value === null) return <span className="muted">—</span>;
  const tone = Math.abs(value) < 0.0005 ? 'var(--muted)' : value > 0 ? 'var(--ice-ink)' : 'var(--danger)';
  return <span style={{ color: tone, fontWeight: 600 }}>{value > 0 ? '+' : ''}{formatPercent(value)}</span>;
}
