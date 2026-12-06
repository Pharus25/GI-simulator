import { useEffect, useMemo, useRef, useState } from 'react';
import { acceptsCollision, actionParam, actionSuggestions, checkCustomAction, filterSuggestions, withActionParam, type ActionSuggestion } from '../model/actions';
import { actionLabel, ELEMENT_COLORS } from '../model/labels';
import { planActionCount, type ActionItem, type Plan, type PlanIssue, type PlanLocation, type Step } from '../model/rotation';
import { parseScript, printScript, ScriptError } from '../model/script';
import type { Catalog, CatalogCharacter, Team } from '../model/types';
import { Icon, NumberInput, Popover, Stepper } from './ui';

interface Props {
  plan: Plan;
  team: Team;
  catalog: Catalog | null;
  issues: PlanIssue[];
  errorLocation: PlanLocation | null;
  onChange: (plan: Plan) => void;
}

type Path = number[];
const samePath = (a?: Path, b?: Path) => !!a && !!b && a.length === b.length && a.every((v, i) => v === b[i]);

// ---- 不可变更新 ----
function updateSteps(steps: Step[], container: Path, fn: (steps: Step[]) => Step[]): Step[] {
  if (!container.length) return fn(steps);
  const [head, ...rest] = container;
  return steps.map((step, i) => (i === head && step.kind === 'repeat' ? { ...step, steps: updateSteps(step.steps, rest, fn) } : step));
}

function updateItems(items: ActionItem[], path: Path, fn: (item: ActionItem) => ActionItem[]): ActionItem[] {
  const [head, ...rest] = path;
  return items.flatMap((item, i) => {
    if (i !== head) return [item];
    if (!rest.length) return fn(item);
    return item.kind === 'group' ? [{ ...item, items: updateItems(item.items, rest, fn) }] : [item];
  });
}

export function RotationSection({ plan, team, catalog, issues, errorLocation, onChange }: Props) {
  const [mode, setMode] = useState<'blocks' | 'text'>('blocks');
  const [text, setText] = useState('');
  const [textError, setTextError] = useState<string | null>(null);
  const [open, setOpen] = useState<string | null>(null);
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
    setMode(next);
  };

  const editText = (value: string) => {
    setText(value);
    try {
      const parsed = parseScript(value, { actors });
      fromText.current = parsed;
      onChange(parsed);
      setTextError(null);
    } catch (error) {
      setTextError(error instanceof ScriptError ? error.message : String(error));
    }
  };

  const setRotation = (index: number, patch: Partial<Plan['rotations'][number]>) =>
    onChange({ rotations: plan.rotations.map((r, i) => (i === index ? { ...r, ...patch } : r)) });
  const editContainer = (rotation: number, container: Path, fn: (steps: Step[]) => Step[]) =>
    setRotation(rotation, { steps: updateSteps(plan.rotations[rotation].steps, container, fn) });

  return (
    <section aria-labelledby="rot-title" className="card card-pad">
      <div className="section-head">
        <div className="grow">
          <div className="over">RECETTE · 第二步</div>
          <h2 id="rot-title" className="section-title">手法</h2>
        </div>
        <div className="seg" role="group" aria-label="编辑方式">
          <button type="button" aria-pressed={mode === 'blocks'} onClick={() => switchMode('blocks')}>积木</button>
          <button type="button" aria-pressed={mode === 'text'} onClick={() => switchMode('text')}>文本</button>
        </div>
      </div>

      {mode === 'text' ? (
        <>
          <label className="visually-hidden" htmlFor="script">手法文本</label>
          <textarea id="script" className="script" spellCheck={false} value={text} onChange={(e) => editText(e.target.value)} rows={Math.max(12, text.split('\n').length + 2)} />
          {textError ? (
            <div className="script-error" role="alert">{textError}（积木视图保留上一次写对的内容）</div>
          ) : (
            <div className="hint" style={{ paddingTop: 10 }}>
              和积木实时同步。<code>attack:2</code> 连按两次，<code>[attack:2, dash]:2</code> 这一段重复两次，<code>wait 2.5s;</code> 等待，
              <code>repeat 3 {'{ … }'}</code> 重复一组步骤。角色可以写中文名。
            </div>
          )}
          {errorLocation && <div className="script-error">模拟在第 {errorLocation.rotation + 1} 个循环的第 {errorLocation.steps.map((s) => s + 1).join(' → ')} 步停下了，切到积木视图可以看到标出的位置。</div>}
        </>
      ) : (
        <>
          {plan.rotations.map((rotation, r) => (
            <div key={r} style={{ marginBottom: 12 }}>
              <div className="rot-bar">
                <input className="rot-name" aria-label="循环名称" value={rotation.name} placeholder="未命名循环" onChange={(e) => setRotation(r, { name: e.target.value })} />
                <span className="muted">整套重复</span>
                <Stepper value={rotation.repeat} max={100} label="整套重复次数" onChange={(repeat) => setRotation(r, { repeat })} />
                <span style={{ flex: 1 }} />
                <span className="small muted">共 {planActionCount({ rotations: [rotation] })} 个动作</span>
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
                editContainer={editContainer}
              />
            </div>
          ))}
          {!plan.rotations.length && (
            <button type="button" className="btn btn-dashed" onClick={() => onChange({ rotations: [{ name: '', repeat: 1, steps: [] }] })}>
              ＋ 新建一个循环
            </button>
          )}
        </>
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
  editContainer: (rotation: number, container: Path, fn: (steps: Step[]) => Step[]) => void;
}

function StepList(props: ListProps) {
  const { steps, container, rotation, party, editContainer } = props;
  const edit = (fn: (steps: Step[]) => Step[]) => editContainer(rotation, container, fn);
  const nextActor = () => {
    const last = [...steps].reverse().find((s) => s.kind === 'actor');
    const index = last && last.kind === 'actor' ? party.findIndex((p) => p.key === last.actor) : -1;
    return party[(index + 1) % party.length]?.key ?? party[0]?.key;
  };
  const containerIssues = props.issues.filter((i) => i.rotation === rotation && samePath(i.steps, container));
  return (
    <>
      <ol className="steps">
        {steps.map((step, index) => (
          <StepRow key={index} {...props} step={step} index={index} path={[...container, index]} count={steps.length} edit={edit} />
        ))}
      </ol>
      {container.length > 0 && containerIssues.map((issue, i) => <div key={i} className="issue">{issue.message}</div>)}
      <div className="add-row">
        <button type="button" className="btn" onClick={() => edit((s) => [...s, { kind: 'actor', actor: nextActor(), items: [] }])} disabled={!party.length}>＋ 角色动作</button>
        <button type="button" className="btn" onClick={() => edit((s) => [...s, { kind: 'wait', seconds: 1 }])}>＋ 等待</button>
        {container.length === 0 && (
          <button type="button" className="btn" onClick={() => edit((s) => [...s, { kind: 'repeat', times: 2, steps: [{ kind: 'actor', actor: nextActor(), items: [] }] }])}>
            ＋ 重复一组步骤
          </button>
        )}
      </div>
    </>
  );
}

function StepRow(props: ListProps & { step: Step; index: number; path: Path; count: number; edit: (fn: (steps: Step[]) => Step[]) => void }) {
  const { step, index, path, count, edit, party, rotation, errorLocation, open, setOpen } = props;
  const replace = (next: Step) => edit((s) => s.map((x, i) => (i === index ? next : x)));
  const move = (delta: number) =>
    edit((s) => {
      const copy = [...s];
      [copy[index], copy[index + delta]] = [copy[index + delta], copy[index]];
      return copy;
    });
  const stepIssues = props.issues.filter((i) => i.rotation === rotation && samePath(i.steps, path));
  const engineHere = errorLocation && errorLocation.rotation === rotation && samePath(errorLocation.steps, path);
  const member = step.kind === 'actor' ? party.find((p) => p.key === step.actor) : undefined;
  const key = `${rotation}/${path.join('.')}`;

  return (
    <li className={`step${stepIssues.length || engineHere ? ' has-error' : ''}`}>
      <div className="step-no">{index + 1}</div>
      {step.kind === 'actor' && (
        <>
          <div className="step-who">
            <span className="dot" style={{ background: member?.info ? ELEMENT_COLORS[member.info.element].solid : '#C9BFA9' }} />
            <select aria-label="谁来做这一步" value={step.actor} onChange={(e) => replace({ ...step, actor: e.target.value })}>
              {!member && <option value={step.actor}>{step.actor}（不在队伍）</option>}
              {party.map((p) => <option key={p.key} value={p.key}>{p.name}</option>)}
            </select>
          </div>
          <div className="chips chips-actor">
            <ItemChips
              items={step.items}
              prefix={[]}
              actions={member?.info?.actions ?? []}
              labels={member?.info?.action_labels}
              info={member?.info}
              errorItem={engineHere ? errorLocation?.item : undefined}
              openKey={open}
              keyBase={key}
              setOpen={setOpen}
              onItems={(fn) => replace({ ...step, items: fn(step.items) })}
            />
            <span style={{ position: 'relative' }}>
              <button type="button" className="chip chip-add" aria-label="在这一步末尾添加动作" onClick={() => setOpen(open === `${key}+` ? null : `${key}+`)}>
                <Icon name="plus" size={14} />
              </button>
              {open === `${key}+` && (
                <ActionMenu
                  info={member?.info}
                  onClose={() => setOpen(null)}
                  onPick={(name) => {
                    const last = step.items[step.items.length - 1];
                    const items: ActionItem[] =
                      last?.kind === 'action' && last.name === name
                        ? [...step.items.slice(0, -1), { ...last, count: last.count + 1 }]
                        : [...step.items, { kind: 'action', name, count: 1 }];
                    replace({ ...step, items });
                  }}
                />
              )}
            </span>
          </div>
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
        <button type="button" className="icon-btn" aria-label="上移" disabled={index === 0} onClick={() => move(-1)}><Icon name="up" size={16} /></button>
        <button type="button" className="icon-btn" aria-label="下移" disabled={index === count - 1} onClick={() => move(1)}><Icon name="down" size={16} /></button>
        <button type="button" className="icon-btn" aria-label="删除这一步" onClick={() => edit((s) => s.filter((_, i) => i !== index))}><Icon name="trash" size={16} /></button>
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

interface ChipProps {
  items: ActionItem[];
  prefix: Path;
  actions: string[];
  labels?: Record<string, string>;
  info?: CatalogCharacter;
  errorItem?: Path;
  openKey: string | null;
  keyBase: string;
  setOpen: (key: string | null) => void;
  onItems: (fn: (items: ActionItem[]) => ActionItem[]) => void;
}

function ItemChips({ items, prefix, actions, labels, info, errorItem, openKey, keyBase, setOpen, onItems }: ChipProps) {
  return (
    <>
      {items.map((item, index) => {
        const path = [...prefix, index];
        const key = `${keyBase}:${path.join('.')}`;
        const isOpen = openKey === key;
        const toggle = () => setOpen(isOpen ? null : key);
        const change = (fn: (item: ActionItem) => ActionItem[]) => {
          onItems((all) => updateItems(all, path, fn));
        };
        if (item.kind === 'group') {
          return (
            <span key={index} className="group">
              <span className="group-mark" aria-hidden="true">[</span>
              <ItemChips items={item.items} prefix={path} actions={actions} labels={labels} info={info} errorItem={errorItem} openKey={openKey} keyBase={keyBase} setOpen={setOpen} onItems={onItems} />
              <span className="group-mark" aria-hidden="true">]</span>
              <span style={{ position: 'relative' }}>
                <button type="button" className="group-times" aria-label={`这一组重复 ${item.times} 次，点开修改`} onClick={toggle}>×{item.times}</button>
                {isOpen && (
                  <Popover label="修改这一组" onClose={() => setOpen(null)}>
                    <div className="popover-title">括号里的动作重复几次</div>
                    <div className="popover-row">
                      <Stepper value={item.times} max={50} label="重复次数" onChange={(times) => change(() => [{ ...item, times }])} />
                    </div>
                    <hr />
                    <button type="button" className="item" onClick={() => { change(() => Array.from({ length: item.times }, () => item.items).flat()); setOpen(null); }}>
                      拆开括号
                    </button>
                    <button type="button" className="item danger" onClick={() => { change(() => []); setOpen(null); }}>删除这一组</button>
                  </Popover>
                )}
              </span>
            </span>
          );
        }
        const { label, tone, detail } = actionLabel(item.name, labels);
        const error = samePath(errorItem, path);
        return (
          <span key={index} style={{ position: 'relative' }}>
            <button
              type="button"
              className={`chip${tone === 'plain' ? '' : ` chip-${tone}`}${error ? ' chip-error' : ''}`}
              aria-haspopup="dialog"
              aria-expanded={isOpen}
              aria-label={`${label}${detail ?? ''}${item.count > 1 ? ` ×${item.count}` : ''}${error ? '（出错）' : ''}，点开修改`}
              onClick={toggle}
            >
              {label}
              {detail && <span className="chip-detail">{detail}</span>}
              {item.count > 1 && <b>×{item.count}</b>}
            </button>
            {isOpen && (
              <Popover label={`修改「${label}」`} onClose={() => setOpen(null)}>
                <div className="popover-title">连续做几次</div>
                <div className="popover-row">
                  <Stepper value={item.count} max={50} label="次数" onChange={(count) => change(() => [{ ...item, count }])} />
                </div>
                {acceptsCollision(item.name, info) && (
                  <label className="popover-row" style={{ cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={actionParam(item.name, 'collision') === 1}
                      onChange={(e) => change(() => [{ ...item, name: withActionParam(item.name, 'collision', e.target.checked ? 1 : undefined) }])}
                    />
                    撞到敌人（另算下坠期间伤害）
                  </label>
                )}
                <hr />
                <div className="popover-title">换成</div>
                <ActionButtons actions={actions} labels={labels} onPick={(name) => { change(() => [{ ...item, name }]); setOpen(null); }} />
                <hr />
                <button type="button" className="item danger" onClick={() => { change(() => []); setOpen(null); }}>删除</button>
              </Popover>
            )}
          </span>
        );
      })}
    </>
  );
}

function ActionButtons({ actions, labels, onPick }: { actions: string[]; labels?: Record<string, string>; onPick: (name: string) => void }) {
  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, padding: '4px 6px' }}>
      {actions.map((name) => {
        const { label, tone } = actionLabel(name, labels);
        return (
          <button key={name} type="button" className={`chip${tone === 'plain' ? '' : ` chip-${tone}`}`} onClick={() => onPick(name)}>{label}</button>
        );
      })}
    </div>
  );
}

function ActionMenu({ info, onPick, onClose }: { info?: CatalogCharacter; onPick: (name: string) => void; onClose: () => void }) {
  const [walk, setWalk] = useState(30);
  const [custom, setCustom] = useState('');
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const actions = info?.actions ?? [];
  const suggestions = useMemo(() => actionSuggestions(info), [info]);
  const matches = filterSuggestions(suggestions, custom);
  // 没有匹配时列出全部，方便改正。
  const shown = matches.length ? matches : suggestions;
  const typed = suggestions.find((s) => s.name === custom.split('[')[0].trim());
  const submit = (text: string) => {
    const check = checkCustomAction(text, info);
    if (!check.ok) return setError(check.message);
    onPick(check.name);
    setCustom('');
    setError(null);
  };
  // 不带参数的直接添加；带参数的填进输入框，补上参数再回车。
  const choose = (s: ActionSuggestion) => {
    if (!s.params.length) return submit(s.name);
    setCustom(`${s.name}[${s.params[0]}=]`);
    setError(null);
    requestAnimationFrame(() => {
      const input = inputRef.current;
      if (input) { input.focus(); input.setSelectionRange(input.value.length - 1, input.value.length - 1); }
    });
  };
  return (
    <Popover label="添加动作" className="popover-action-menu" onClose={onClose}>
      <div className="popover-title">添加动作（可以连续点）</div>
      <ActionButtons actions={actions} labels={info?.action_labels} onPick={onPick} />
      <hr />
      <div className="popover-row">
        <button type="button" className="chip chip-move" onClick={() => onPick(`walk_${walk}`)}>走</button>
        <NumberInput className="wait-input" label="走多少帧" integer min={1} max={3600} value={walk} onChange={setWalk} />
        <span className="small muted nowrap">帧（60 帧 = 1 秒）</span>
      </div>
      {/* 没有需要手写的其他动作时不显示输入框；文本模式仍可写任意动作。 */}
      {suggestions.length > 0 && (
        <>
          <form
            className="popover-row"
            onSubmit={(e) => {
              e.preventDefault();
              submit(custom);
            }}
          >
            <input
              ref={inputRef}
              className="input"
              style={{ height: 32 }}
              placeholder="其他动作：输入筛选，或从下面选"
              aria-label="其他动作名"
              aria-invalid={error ? true : undefined}
              value={custom}
              onChange={(e) => { setCustom(e.target.value); setError(null); }}
            />
            <button type="submit" className="chip" disabled={!custom.trim()}>添加</button>
          </form>
          {error ? (
            <div className="action-help action-error" role="alert">{error}</div>
          ) : typed?.params.length ? (
            <div className="action-help">可选参数：{typed.params.join('、')}；写法 {typed.name}[{typed.params[0]}=1]，多个参数用逗号分开，数值为整数。</div>
          ) : null}
          {shown.length > 0 && (
            <ul className="action-suggestions" aria-label="其他可用动作">
              {shown.map((s) => (
                <li key={s.name}>
                  <button type="button" onClick={() => choose(s)}>
                    <span className="action-suggestion-name">{s.label || s.name}</span>
                    {s.label && <code>{s.name}</code>}
                    {s.params.length > 0 && <span className="action-suggestion-params">参数 {s.params.join('、')}</span>}
                  </button>
                </li>
              ))}
            </ul>
          )}
          {suggestions.length > 0 && !matches.length && !error && <div className="action-help">没有匹配的动作，下面是全部可用动作。</div>}
        </>
      )}
      <button type="button" className="item" onClick={onClose}>完成</button>
    </Popover>
  );
}
