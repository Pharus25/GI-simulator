import { useEffect, useMemo, useRef, useState, type CSSProperties } from 'react';
import { ELEMENT_NAMES, formatNumber, formatPercent, formatSeconds, PANEL_FIELDS } from '../model/labels';
import type { BattleSummary, Catalog, Element } from '../model/types';
import { describeEngineError, settingsSummary, shareColor } from './RunPanel';
import type { RunOptions, Team } from '../model/types';
import { Icon, namecardUrl, Sticker } from './ui';
import { WeaponCompare } from './WeaponCompare';
import { EnergyChart } from './EnergyChart';
import { BurstEnergyCard } from './BurstEnergyCard';
import { TimelineChart } from './Timeline';
import { isShort } from '../model/energy';
import type { RunRequest } from '../model/compare';

function BillRow({ label, note, value, total }: { label: string; note?: string; value: string; total?: boolean }) {
  return (
    <div className={`bill-row${total ? ' bill-total' : ''}`}>
      <span className="bill-label">{label}{note && <span className="bill-note">{note}</span>}</span>
      <span className="bill-leader" aria-hidden="true" />
      <span className="bill-value">{value}</span>
    </div>
  );
}

interface Props {
  result: BattleSummary;
  request: RunRequest | null;
  /** 主模拟的耗时，换武器对比用来估计时间。 */
  elapsedMs: number | null;
  stale: boolean;
  title: string;
  team: Team;
  options: RunOptions;
  catalog: Catalog | null;
  onBack: () => void;
}

type Tab = 'overview' | 'timeline' | 'log' | 'energy' | 'panels' | 'compare';
const PAGE = 60;

export function Report({ result, request, elapsedMs, stale, title, team, options, catalog, onBack }: Props) {
  const [tab, setTab] = useState<Tab>('overview');
  const [who, setWho] = useState<number | 'all'>('all');
  const [openRow, setOpenRow] = useState<number | null>(null);
  const [shown, setShown] = useState(PAGE);
  // 筛选某个角色时，多人共同触发的反应按贡献者匹配（不论记在谁名下），这样各行计入的伤害加起来等于该角色的总伤害。
  const logs = useMemo(() => result.logs.filter((l) => who === 'all'
    || (l.contributors ? l.contributors.some((c) => c.id === who) : l.actor === who)), [result, who]);
  // 当前筛选下的小结：合计与最高一击都按计入的伤害算，和列表每行右边的数字一致。
  const summary = useMemo(() => {
    let total = 0;
    let best = -1;
    let bestAmount = -Infinity;
    logs.forEach((log, i) => {
      const amount = (who === 'all' ? undefined : log.contributors?.find((c) => c.id === who)?.amount) ?? log.amount;
      total += amount;
      if (amount > bestAmount) { best = i; bestAmount = amount; }
    });
    return { total, best, bestAmount, shared: logs.some((l) => l.contributors) };
  }, [logs, who]);
  // 点「最高一击」后要滚到的行；该行可能还没显示出来，等渲染完再滚。
  const [jump, setJump] = useState<{ row: number } | null>(null);
  const jumpRef = useRef<HTMLButtonElement>(null);
  useEffect(() => { if (jump) jumpRef.current?.scrollIntoView({ block: 'center' }); }, [jump]);
  const jumpTo = (row: number) => {
    setShown((n) => Math.max(n, Math.ceil((row + 1) / PAGE) * PAGE));
    setOpenRow(row);
    setJump({ row });
  };
  const colorById = useMemo(() => new Map(result.characters.map((c, i) => [c.id, shareColor(c.id, catalog, i)])), [result, catalog]);
  const colorByName = useMemo(() => new Map(result.characters.map((c) => [c.name, colorById.get(c.id)!])), [result, colorById]);
  const top = result.skills.slice(0, 12);
  const topShare = top.reduce((sum, s) => sum + s.share, 0);
  const maxSkill = top[0]?.damage || 1;
  const bursts = result.burst_energy ?? [];
  const shortBursts = bursts.filter(isShort);
  // 打开过换武器对比后一直挂着，切到别的标签页时计算不中断。
  const [compareOpened, setCompareOpened] = useState(false);
  const nameOf = (id: number | null) => (id === null ? '' : result.names[String(id)] ?? String(id));

  return (
    <div className="wrap report">
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'center' }}>
        <button type="button" className="btn btn-ghost" onClick={onBack} style={{ paddingLeft: 4 }}>
          <Icon name="left" size={16} />返回工作台
        </button>
      </div>

      <div className="report-head" style={{ '--namecard-strip': namecardUrl('strip') } as CSSProperties}>
        <div className="over">L'ADDITION · 模拟报告</div>
        <h1 className="serif" style={{ margin: '4px 0 6px', fontSize: 32, fontWeight: 700 }}>{title}</h1>
        <div className="muted" style={{ fontSize: 14 }}>
          {settingsSummary(team, options)}
          {stale && <span className="badge badge-stale" style={{ marginLeft: 10 }}>配置改过了，这份报告已过期</span>}
        </div>
      </div>

      {!result.completed && <div className="alert">{describeEngineError(result.error, result.names, catalog)}。下面的数字只统计到停下的位置。</div>}

      {/* 汇总写成一张账单：明细行用点线连到数字，最后一行是 DPS「合计」，右边盖一枚主厨表情章。 */}
      <div className="card bill ornate">
        <div className="bill-lines">
          <div className="bill-head">爱可菲的实验厨房</div>
          <BillRow label="总伤害" value={formatNumber(result.total_damage)} />
          <BillRow label="战斗时长" note={`${formatNumber(result.duration_frames)} 帧 · ${result.rotations.length} 轮`} value={formatSeconds(result.duration_frames)} />
          <BillRow label="记录的伤害段数" note={result.completed ? '全部动作顺利完成' : '中途停下'} value={formatNumber(result.logs.length)} />
          {bursts.length > 0 && (
            <BillRow label="能量不够的爆发" note={shortBursts.length ? `最多差 ${formatNumber(Math.max(...shortBursts.map((b) => b.missing)), 1)} 点，见「能量」页` : '每次都够'} value={`${shortBursts.length} / ${bursts.length}`} />
          )}
          <BillRow label="每秒伤害 DPS" value={formatNumber(result.dps)} total />
        </div>
        {!stale && <Sticker mood={result.completed ? 'proud' : 'cooking'} className="bill-stamp" />}
      </div>

      <div className="tabs" role="tablist" aria-label="报告内容">
        {([['overview', '概览'], ['timeline', '时间轴'], ['log', '逐段伤害'], ['energy', '能量'], ['panels', '开场面板'], ...(request ? [['compare', '换武器对比']] : [])] as [Tab, string][]).map(([id, label]) => (
          <button key={id} type="button" role="tab" aria-selected={tab === id} onClick={() => { setTab(id); if (id === 'compare') setCompareOpened(true); }}>{label}</button>
        ))}
      </div>

      {tab === 'overview' && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 24, alignItems: 'flex-start' }}>
          <section className="card card-pad" style={{ flex: '1 1 380px', minWidth: 0 }}>
            <h2 className="serif" style={{ margin: '0 0 4px', fontSize: 19, fontWeight: 600 }}>谁打了多少</h2>
            <div className="small muted" style={{ marginBottom: 18 }}>按角色汇总，含后台和反应伤害</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              {result.characters.map((c) => (
                <div key={c.id}>
                  <div style={{ display: 'flex', alignItems: 'baseline', gap: 10, marginBottom: 6, fontSize: 14 }}>
                    <b>{c.name}</b>
                    <span className="small muted" style={{ flex: 1 }}>{formatNumber(c.damage)}</span>
                    <b>{formatPercent(c.share)}</b>
                  </div>
                  <div className="bar-track"><div style={{ width: `${c.share * 100}%`, background: colorById.get(c.id) }} /></div>
                </div>
              ))}
            </div>
            {result.rotations.length > 1 && (
              <>
                <h3 style={{ margin: '24px 0 10px', fontSize: 15 }}>每一轮</h3>
                {result.rotations.map((r) => (
                  <div key={r.index} className="share-row" style={{ padding: '4px 0' }}>
                    <span className="grow">第 {r.index + 1} 轮{r.name ? ` · ${r.name}` : ''}</span>
                    <span className="small muted">{formatSeconds(r.end_frame - r.start_frame)}</span>
                    <b>{formatNumber(r.dps)}/秒</b>
                  </div>
                ))}
              </>
            )}
          </section>
          <section className="card card-pad" style={{ flex: '1.4 1 480px', minWidth: 0 }}>
            <h2 className="serif" style={{ margin: '0 0 4px', fontSize: 19, fontWeight: 600 }}>伤害来自哪些招式</h2>
            <div className="small muted" style={{ marginBottom: 18 }}>前 {top.length} 项，占总伤害 {formatPercent(topShare, 0)}</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {top.map((s) => (
                <div key={s.name} className="skill-row">
                  <div className="name" title={s.name}>
                    {s.name}
                    <span className="small muted"> · {nameOf(s.actor)}</span>
                  </div>
                  <div className="bar-track" style={{ height: 8 }}>
                    <div style={{ width: `${(s.damage / maxSkill) * 100}%`, background: s.actor !== null ? colorById.get(s.actor) : '#8A8F9C' }} />
                  </div>
                  <b style={{ textAlign: 'right' }}>{formatPercent(s.share)}</b>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}

      {tab === 'timeline' && (
        <TimelineChart result={result} catalog={catalog} onJump={(row) => { setWho('all'); setTab('log'); jumpTo(row); }} />
      )}

      {tab === 'log' && (
        <section className="card" style={{ padding: '8px 0' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, padding: '10px 20px', alignItems: 'center' }}>
            <div className="log-summary">
              <div>
                <b>{formatNumber(logs.length)}</b> 段
                {summary.best >= 0 && (
                  <>
                    {' · '}合计 <b>{formatNumber(summary.total)}</b>
                    {' · '}最高一击{' '}
                    <button type="button" className="link-btn" title="跳到这一击" onClick={() => jumpTo(summary.best)}>{formatNumber(summary.bestAmount)}</button>
                    <span className="small muted">
                      （{who === 'all' && `${nameOf(logs[summary.best].actor)} `}{logs[summary.best].skill}，{(logs[summary.best].frame / 60).toFixed(2)} 秒）
                    </span>
                  </>
                )}
              </div>
              {who !== 'all' && summary.shared && <div className="small muted">多人共同触发的反应只显示计入这名角色的部分。</div>}
            </div>
            <select className="select" style={{ width: 'auto' }} aria-label="按角色筛选" value={who} onChange={(e) => { setWho(e.target.value === 'all' ? 'all' : Number(e.target.value)); setShown(PAGE); setOpenRow(null); setJump(null); }}>
              <option value="all">全部角色</option>
              {result.characters.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </div>
          {logs.slice(0, shown).map((log, i) => {
            const open = openRow === i;
            const mine = who !== 'all' ? log.contributors?.find((c) => c.id === who) : undefined;
            return (
              <div key={i}>
                <button ref={jump?.row === i ? jumpRef : undefined} type="button" className="log-row" aria-expanded={open} onClick={() => setOpenRow(open ? null : i)}>
                  <span className="muted">{(log.frame / 60).toFixed(2)} 秒</span>
                  <span className="muted small hide-sm">{log.frame} 帧</span>
                  <b>{nameOf(log.actor)}</b>
                  <span>
                    {log.skill}
                    {log.reaction && <span className="small" style={{ color: 'var(--gold-ink)' }}> · {log.reaction}</span>}
                    {log.element && <span className="small muted"> · {log.element}</span>}
                    {result.damage_mode === 'sampled' && log.critical && <span className="small" style={{ color: 'var(--danger)' }}> · 暴击</span>}
                    {log.contributors && (
                      <span className="small muted"> · {mine ? `共同触发，总伤害 ${formatNumber(log.amount)}` : `${log.contributors.length} 人共同触发`}</span>
                    )}
                  </span>
                  <span className="serif" style={{ textAlign: 'right', fontWeight: 600 }}>{formatNumber(mine ? mine.amount : log.amount)}</span>
                  <span style={{ color: 'var(--ice)' }} aria-hidden="true">{open ? '−' : '+'}</span>
                </button>
                {open && (
                  <div className="log-buffs">
                    {log.contributors ? (
                      <>
                        <div className="small muted contributor-note">
                          多名角色共同触发：每人按自己的面板和 Buff 各结算一份，总伤害是各人计入之和；结算越低排名越靠后，计入的比例越小。
                        </div>
                        {[...log.contributors].sort((a, b) => Number(b.id === who) - Number(a.id === who)).map((c) => (
                          <div key={c.id} className={`contributor${c.id === who ? ' contributor-self' : ''}`}>
                            <div className="contributor-head">
                              <b>{nameOf(c.id)}</b>
                              <span className="muted small">
                                {c.own != null && `自身结算 ${formatNumber(c.own)}${result.damage_mode === 'expected' ? '（期望）' : ''} · `}
                                {c.rank != null && `排第 ${c.rank} · `}
                                计入 {formatNumber(c.amount)}（占 {formatPercent(log.amount ? c.amount / log.amount : 0, 0)}）
                              </span>
                            </div>
                            {c.buffs.length
                              ? <BuffGroups buffs={c.buffs} attacker={nameOf(c.id)} names={Object.values(result.names)} colorOf={colorByName} />
                              : <div className="muted">没有额外 Buff。</div>}
                          </div>
                        ))}
                      </>
                    ) : log.buffs.length ? <BuffGroups buffs={log.buffs} attacker={nameOf(log.actor)} names={Object.values(result.names)} colorOf={colorByName} /> : <div className="muted">这一击没有额外 Buff。</div>}
                  </div>
                )}
              </div>
            );
          })}
          <div style={{ padding: '14px 20px', borderTop: '1px solid var(--paper-3)', fontSize: 13 }} className="muted">
            显示 {Math.min(shown, logs.length)} / {logs.length} 段
            {shown < logs.length && (
              <> · <button type="button" className="link-btn" onClick={() => setShown(shown + PAGE)}>再显示 {Math.min(PAGE, logs.length - shown)} 段</button></>
            )}
          </div>
        </section>
      )}

      {tab === 'energy' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
          <BurstEnergyCard result={result} colorOf={colorById} />
          <EnergyChart result={result} catalog={catalog} />
        </div>
      )}

      {request && compareOpened && (
        <div hidden={tab !== 'compare'}>
          {stale && <div className="alert" style={{ marginBottom: 16 }}>配置改过了。对比沿用这份报告当时的队伍和手法，想用新配置请回工作台重新模拟。</div>}
          <WeaponCompare result={result} request={request} mainMs={elapsedMs} catalog={catalog} />
        </div>
      )}

      {tab === 'panels' && (
        <section className="card" style={{ padding: '8px 0' }}>
          <div className="small muted" style={{ padding: '12px 20px' }}>
            第一个动作之前的面板，口径与游戏属性界面相同：含元素共鸣、套装与武器被动，不含战斗中获得的 Buff。
          </div>
          <div style={{ overflowX: 'auto' }}>
            <table className="panels">
              <thead>
                <tr>
                  <th>角色</th>
                  {PANEL_FIELDS.map(([, label]) => <th key={label}>{label}</th>)}
                  <th>本元素伤害</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(result.panels).map(([id, panel]) => {
                  const element = catalog?.characters.find((c) => c.id === Number(id))?.element;
                  return (
                    <tr key={id}>
                      <td><b>{result.names[id] ?? id}</b></td>
                      {PANEL_FIELDS.map(([key, , kind]) => <td key={key}>{kind === 'flat' ? formatNumber(panel[key] ?? 0) : formatPercent(panel[key] ?? 0)}</td>)}
                      <td>{element ? `${ELEMENT_NAMES[element as Element]} ${formatPercent(panel[`${element}_damage_bonus`] ?? 0)}` : '—'}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}

/**
 * 一击吃到的 Buff 按提供者分组：引擎给的每条是「提供者 / Buff 名：数值」。
 * 出手的角色排最前，其余按队伍顺序，元素共鸣、外部输入等放最后。
 */
function BuffGroups({ buffs, attacker, names, colorOf }: { buffs: string[]; attacker: string; names: string[]; colorOf: Map<string, string> }) {
  const groups = new Map<string, string[]>();
  for (const buff of buffs) {
    const cut = buff.indexOf(' / ');
    const provider = cut < 0 ? '其他' : buff.slice(0, cut);
    const rest = cut < 0 ? buff : buff.slice(cut + 3);
    groups.set(provider, [...(groups.get(provider) ?? []), rest]);
  }
  const rank = (provider: string) => (provider === attacker ? -1 : names.includes(provider) ? names.indexOf(provider) : names.length);
  const ordered = [...groups].sort((a, b) => rank(a[0]) - rank(b[0]));
  return (
    <>
      {ordered.map(([provider, items]) => (
        <div key={provider} className="buff-group">
          <div className="buff-provider">
            <span className="buff-dot" style={{ background: colorOf.get(provider) ?? 'var(--muted)' }} />
            {provider}<span className="muted small"> · {items.length} 个</span>
          </div>
          {items.map((item, i) => <div key={i} className="buff-item">{item}</div>)}
        </div>
      ))}
    </>
  );
}
