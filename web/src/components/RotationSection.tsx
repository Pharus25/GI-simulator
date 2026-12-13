import { Fragment, useEffect, useMemo, useRef, useState } from 'react';
import { ELEMENT_COLORS } from '../model/labels';
import { cloneStep, insertAt, planActionCount, samePath, updateSteps, type Path, type Plan, type PlanIssue, type PlanLocation, type Step } from '../model/rotation';
import { parseScript, printScript, ScriptError } from '../model/script';
import type { Catalog, CatalogCharacter, Team } from '../model/types';
import { StepActions, type RangePick } from './StepActions';
import type { PlanHistory } from './usePlanHistory';
import { useRotationDrag } from './useRotationDrag';
import { Icon, NumberInput, Popover, Stepper, useCanHover } from './ui';

interface Props {
  plan: Plan;
  team: Team;
  catalog: Catalog | null;
  issues: PlanIssue[];
  errorLocation: PlanLocation | null;
  history: PlanHistory;
}

export function RotationSection({ plan, team, catalog, issues, errorLocation, history }: Props) {
  const onChange = history.change;
  const [mode, setMode] = useState<'blocks' | 'text'>('blocks');
  const [text, setText] = useState('');
  const [textError, setTextError] = useState<string | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [range, setRange] = useState<RangePick | null>(null);
  // 手法改了以后，圈选的起点可能已经不是原来那个动作。
  useEffect(() => setRange(null), [plan]);
  // 文本最近一次解析出的手法；手法从别处改动（换角色、载入示例）时重新生成文本。
  const fromText = useRef<Plan | null>(null);
  useEffect(() => {
    if (mode !== 'text' || plan === fromText.current) return;
    setText(printScript(plan));
    setTextError(null);
  }, [plan, mode]);

  const party = useMemo(
    () =>
      team.party.map((m) => {
        const info = catalog?.characters.find((c) => c.key === m.character.id);
        return { key: m.character.id, name: info?.name ?? m.character.id, info };
      }),
    [team, catalog],
  );
  const actors = useMemo(() => {
    const map = new Map<string, string>();
    party.forEach((p) => {
      map.set(p.key, p.key);
      map.set(p.name, p.key);
    });
    return map;
  }, [party]);

  const switchMode = (next: 'blocks' | 'text') => {
    if (next === mode) return;
    if (next === 'text') {
      setText(printScript(plan));
      setTextError(null);
    }
    history.split();
    setMode(next);
  };

  // 撤销可能回到 fromText 那一份，清掉它才会重新生成文本。
  const travel = (go?: () => void) => {
    if (!go) return;
    fromText.current = null;
    setOpen(null);
    go();
  };
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (!(event.metaKey || event.ctrlKey) || event.altKey || event.key.toLowerCase() !== 'z') return;
      // 输入框里用浏览器自己的撤销；弹窗开着时不动后面的手法。
      if ((event.target as Element).closest('input, textarea') || document.querySelector('[aria-modal="true"]')) return;
      event.preventDefault();
      travel(event.shiftKey ? history.redo : history.undo);
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  });

  const editText = (value: string) => {
    setText(value);
    try {
      const parsed = parseScript(value, { actors });
      fromText.current = parsed;
      onChange(parsed, 'text');
      setTextError(null);
    } catch (error) {
      setTextError(error instanceof ScriptError ? error.message : String(error));
    }
  };

  const setRotation = (index: number, patch: Partial<Plan['rotations'][number]>, tag?: string) =>
    onChange({ rotations: plan.rotations.map((r, i) => (i === index ? { ...r, ...patch } : r)) }, tag);
  const editContainer = (rotation: number, container: Path, fn: (steps: Step[]) => Step[]) =>
    setRotation(rotation, { steps: updateSteps(plan.rotations[rotation].steps, container, fn) });

  // 副本插在原循环下方；后面循环的下标都变了，先关掉打开的浮层。
  const copyRotation = (index: number) => {
    const source = plan.rotations[index];
    const copy = { ...source, name: source.name ? `${source.name}（副本）` : '', steps: source.steps.map(cloneStep) };
    setOpen(null);
    onChange({ rotations: insertAt(plan.rotations, index + 1, copy) });
  };

  const { root, onPointerDown, overlay } = useRotationDrag({
    plan,
    onStart: () => { setOpen(null); setRange(null); },
    onDrop: (next) => onChange(next),
  });

  return (
    <section aria-labelledby="rot-title" className="card card-pad">
      <div className="section-head">
        <div className="grow">
          <div className="over">RECETTE · 第二步</div>
          <h2 id="rot-title" className="section-title">手法</h2>
        </div>
        <div className="history-btns">
          <button type="button" className="icon-btn" aria-label="撤销手法改动" title="撤销手法改动" disabled={!history.undo} onClick={() => travel(history.undo)}>
            <Icon name="undo" size={16} />
          </button>
          <button type="button" className="icon-btn" aria-label="重做手法改动" title="重做手法改动" disabled={!history.redo} onClick={() => travel(history.redo)}>
            <Icon name="redo" size={16} />
          </button>
        </div>
        <div className="seg" role="group" aria-label="编辑方式">
          <button type="button" aria-pressed={mode === 'blocks'} onClick={() => switchMode('blocks')}>点选</button>
          <button type="button" aria-pressed={mode === 'text'} onClick={() => switchMode('text')}>文本</button>
        </div>
      </div>

      {mode === 'text' ? (
        <>
          <label className="visually-hidden" htmlFor="script">手法文本</label>
          <textarea id="script" className="script" spellCheck={false} value={text} onChange={(e) => editText(e.target.value)} rows={Math.max(12, text.split('\n').length + 2)} />
          {textError && <div className="script-error" role="alert">{textError}</div>}
          {errorLocation && <div className="script-error">模拟在第 {errorLocation.rotation + 1} 个循环的第 {errorLocation.steps.map((s) => s + 1).join(' → ')} 步停下了。</div>}
        </>
      ) : (
        <div ref={root} onPointerDown={onPointerDown}>
          {plan.rotations.map((rotation, r) => (
            <div key={r} data-rotation={r} style={{ marginBottom: 12 }}>
              <div className="rot-bar">
                <input className="rot-name" aria-label="循环名称" value={rotation.name} placeholder="未命名循环" onFocus={history.split} onChange={(e) => setRotation(r, { name: e.target.value }, `name${r}`)} />
                <span className="muted">整套重复</span>
                <Stepper value={rotation.repeat} max={100} label="整套重复次数" onChange={(repeat) => setRotation(r, { repeat })} />
                <span style={{ flex: 1 }} />
                <span className="small muted">共 {planActionCount({ rotations: [rotation] })} 个动作</span>
                <button type="button" className="icon-btn" aria-label="复制这个循环" title="复制这个循环" onClick={() => copyRotation(r)}>
                  <Icon name="copy" size={16} />
                </button>
                {plan.rotations.length > 1 && (
                  <button type="button" className="icon-btn" aria-label="删除这个循环" onClick={() => onChange({ rotations: plan.rotations.filter((_, i) => i !== r) })}>
                    <Icon name="trash" size={16} />
                  </button>
                )}
              </div>
              <StepList
                steps={rotation.steps}
                container={[]}
                rotation={r}
                party={party}
                issues={issues}
                errorLocation={errorLocation}
                open={open}
                setOpen={setOpen}
                range={range}
                setRange={setRange}
                editContainer={editContainer}
              />
            </div>
          ))}
          <button type="button" className="btn btn-dashed" onClick={() => { setOpen(null); onChange({ rotations: [...plan.rotations, { name: '', repeat: 1, steps: [] }] }); }}>
            ＋ 新建一个循环
          </button>
          {overlay}
        </div>
      )}
    </section>
  );
}

interface ListProps {
  steps: Step[];
  container: Path;
  rotation: number;
  party: { key: string; name: string; info?: CatalogCharacter }[];
  issues: PlanIssue[];
  errorLocation: PlanLocation | null;
  open: string | null;
  setOpen: (key: string | null) => void;
  range: RangePick | null;
  setRange: (range: RangePick | null) => void;
  editContainer: (rotation: number, container: Path, fn: (steps: Step[]) => Step[]) => void;
}

/** 要新加的步骤：某个角色的动作、等待，或一段重复。 */
type NewStep = { actor: string } | 'wait' | 'repeat';

function StepList(props: ListProps) {
  const { steps, container, rotation, party, setOpen, editContainer } = props;
  const edit = (fn: (steps: Step[]) => Step[]) => editContainer(rotation, container, fn);
  // 新角色步骤默认轮到插入位置之前最后出手角色的下一位。
  const nextActor = (at: number) => {
    const last = steps.slice(0, at).reverse().find((s) => s.kind === 'actor');
    const index = last && last.kind === 'actor' ? party.findIndex((p) => p.key === last.actor) : -1;
    return party[(index + 1) % party.length]?.key ?? party[0]?.key;
  };
  const insert = (at: number, what: NewStep) => {
    const actorStep = (actor: string): Step => ({ kind: 'actor', actor, items: [] });
    const step: Step =
      what === 'wait' ? { kind: 'wait', seconds: 1 }
        : what === 'repeat' ? { kind: 'repeat', times: 2, steps: [actorStep(nextActor(at))] }
          : actorStep(what.actor);
    edit((s) => insertAt(s, at, step));
    // 新加的角色步骤还是空的，直接打开它的动作菜单。
    setOpen(typeof what === 'object' ? `${rotation}/${[...container, at].join('.')}+` : null);
  };
  // 重复段里不能再嵌重复段；没有队员时不能加角色步骤。
  const canRepeat = container.length === 0 && party.length > 0;
  const containerIssues = props.issues.filter((i) => i.rotation === rotation && samePath(i.steps, container));
  return (
    <>
      <ol className="steps" data-steps={container.join('.')}>
        {steps.map((step, index) => (
          <StepRow key={index} {...props} step={step} index={index} path={[...container, index]} count={steps.length} edit={edit} canRepeat={canRepeat} insert={insert} />
        ))}
      </ol>
      {container.length > 0 && containerIssues.map((issue, i) => <div key={i} className="issue">{issue.message}</div>)}
      <div className="add-row">
        <button type="button" className="btn" onClick={() => insert(steps.length, { actor: nextActor(steps.length) })} disabled={!party.length}>＋ 角色动作</button>
        <button type="button" className="btn" onClick={() => insert(steps.length, 'wait')}>＋ 等待</button>
        {canRepeat && (
          <button type="button" className="btn" onClick={() => insert(steps.length, 'repeat')}>＋ 重复一组步骤</button>
        )}
      </div>
    </>
  );
}

interface RowProps extends ListProps {
  step: Step;
  index: number;
  path: Path;
  count: number;
  edit: (fn: (steps: Step[]) => Step[]) => void;
  canRepeat: boolean;
  insert: (at: number, what: NewStep) => void;
}

/** 可以插入的步骤：队伍里每个角色、等待、重复一组步骤。 */
function NewStepPicks({ party, canRepeat, onPick }: { party: ListProps['party']; canRepeat: boolean; onPick: (what: NewStep) => void }) {
  return (
    <div className="popover-chips">
      {party.map((p) => (
        <button key={p.key} type="button" className="chip" onClick={() => onPick({ actor: p.key })}>
          <span className="dot" style={{ background: p.info ? ELEMENT_COLORS[p.info.element].solid : '#C9BFA9' }} />{p.name}
        </button>
      ))}
      <button type="button" className="chip chip-move" onClick={() => onPick('wait')}>等待</button>
      {canRepeat && <button type="button" className="chip chip-move" onClick={() => onPick('repeat')}>重复一组步骤</button>}
    </div>
  );
}

function StepRow(props: RowProps) {
  const { step, index, path, count, edit, canRepeat, insert, party, rotation, errorLocation, open, setOpen } = props;
  const replace = (next: Step) => edit((s) => s.map((x, i) => (i === index ? next : x)));
  const move = (delta: number) =>
    edit((s) => {
      const copy = [...s];
      [copy[index], copy[index + delta]] = [copy[index + delta], copy[index]];
      return copy;
    });
  const copy = () => { edit((s) => insertAt(s, index + 1, cloneStep(step))); setOpen(null); };
  const canHover = useCanHover();
  const stepIssues = props.issues.filter((i) => i.rotation === rotation && samePath(i.steps, path));
  const engineHere = errorLocation && errorLocation.rotation === rotation && samePath(errorLocation.steps, path);
  const member = step.kind === 'actor' ? party.find((p) => p.key === step.actor) : undefined;
  const key = `${rotation}/${path.join('.')}`;

  return (
    <li className={`step${stepIssues.length || engineHere ? ' has-error' : ''}`} data-step={path.join('.')}>
      <div className={`step-gap${open === `${key}^` ? ' is-open' : ''}`}>
        <button type="button" className="gap-hit" aria-label="在这里插入一步" title="在这里插入一步" onClick={() => setOpen(open === `${key}^` ? null : `${key}^`)}>
          <Icon name="plus" size={12} />
        </button>
        {open === `${key}^` && (
          <Popover label="在这里插入一步" className="popover-wide popover-center" onClose={() => setOpen(null)}>
            <div className="popover-title">在这里插入</div>
            <NewStepPicks party={party} canRepeat={canRepeat} onPick={(what) => insert(index, what)} />
          </Popover>
        )}
      </div>
      <div className="step-no" data-handle title="按住拖动这一步">{index + 1}</div>
      {step.kind === 'actor' && (
        <>
          <div className="step-who">
            <span className="dot" style={{ background: member?.info ? ELEMENT_COLORS[member.info.element].solid : '#C9BFA9' }} />
            <select aria-label="谁来做这一步" value={step.actor} onChange={(e) => replace({ ...step, actor: e.target.value })}>
              {!member && <option value={step.actor}>{step.actor}（不在队伍）</option>}
              {party.map((p) => <option key={p.key} value={p.key}>{p.name}</option>)}
            </select>
          </div>
          <StepActions
            items={step.items}
            keyBase={key}
            info={member?.info}
            errorItem={engineHere ? errorLocation?.item : undefined}
            open={open}
            setOpen={setOpen}
            range={props.range}
            setRange={props.setRange}
            onItems={(items) => replace({ ...step, items })}
          />
        </>
      )}
      {step.kind === 'wait' && (
        <div className="chips">
          <span className="step-who" style={{ fontWeight: 700 }}>等待</span>
          <NumberInput className="wait-input" label="等待秒数" min={0} max={3600} value={step.seconds} onChange={(seconds) => replace({ ...step, seconds })} />
          <span className="muted small">秒</span>
        </div>
      )}
      {step.kind === 'pickup' && (
        <div className="chips">
          <span className="step-who" style={{ fontWeight: 700 }}>拾取晶片</span>
          <select className="select" style={{ width: 'auto', height: 32 }} aria-label="拾取哪种晶片" value={step.element} onChange={(e) => replace({ ...step, element: e.target.value })}>
            {[['any', '任意'], ['pyro', '火'], ['hydro', '水'], ['electro', '雷'], ['cryo', '冰']].map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </div>
      )}
      {step.kind === 'repeat' && (
        <div className="repeat-box">
          <div className="repeat-head">
            <span>下面几步重复</span>
            <Stepper value={step.times} max={100} label="重复次数" onChange={(times) => replace({ ...step, times })} />
          </div>
          <StepList {...props} steps={step.steps} container={path} />
        </div>
      )}
      <div className="step-tools">
        {/* 有鼠标时拖行首的序号换位置。 */}
        {!canHover && (
          <>
            <button type="button" className="icon-btn" aria-label="上移" disabled={index === 0} onClick={() => move(-1)}><Icon name="up" size={16} /></button>
            <button type="button" className="icon-btn" aria-label="下移" disabled={index === count - 1} onClick={() => move(1)}><Icon name="down" size={16} /></button>
          </>
        )}
        <button type="button" className="icon-btn" aria-label="删除这一步" onClick={() => edit((s) => s.filter((_, i) => i !== index))}><Icon name="trash" size={16} /></button>
        {/* 有鼠标时点两步之间的缝隙插入，这里只剩复制。 */}
        {canHover ? (
          <button type="button" className="icon-btn" aria-label="复制这一步" title="复制这一步" onClick={copy}><Icon name="copy" size={16} /></button>
        ) : (
          <span style={{ position: 'relative' }}>
            <button type="button" className="icon-btn" aria-label="复制、插入步骤" aria-haspopup="dialog" aria-expanded={open === `${key}~`}
              onClick={() => setOpen(open === `${key}~` ? null : `${key}~`)}>
              <Icon name="more" size={16} />
            </button>
            {open === `${key}~` && (
              <Popover label="复制、插入步骤" className="popover-right popover-wide" onClose={() => setOpen(null)}>
                <button type="button" className="item" onClick={copy}>
                  <Icon name="copy" size={16} />复制这一步
                </button>
                {([['在上方插入', index], ['在下方插入', index + 1]] as const).map(([title, at]) => (
                  <Fragment key={title}>
                    <hr />
                    <div className="popover-title">{title}</div>
                    <NewStepPicks party={party} canRepeat={canRepeat} onPick={(what) => insert(at, what)} />
                  </Fragment>
                ))}
              </Popover>
            )}
          </span>
        )}
      </div>
      {(stepIssues.length > 0 || engineHere) && (
        <div className="issue" style={{ paddingLeft: 34 }}>
          {stepIssues.map((i) => i.message).join(' ')}
          {engineHere && ' 模拟在这一步停下了，原因见右侧。'}
        </div>
      )}
    </li>
  );
}
