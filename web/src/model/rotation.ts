/**
 * 手法的编辑模型。积木和文本两种视图都编辑同一个 Plan，提交模拟时再展开成引擎的 sequence JSON。
 *
 * 与引擎格式的区别：引擎里一个角色的动作是扁平的字符串列表；这里允许「普攻 ×2」和「[普攻 ×2, 闪避] ×2」
 * 这样的计数与分组，展开后才是引擎的动作列表。步骤（角色、等待、拾取、重复段）与引擎一一对应，
 * 所以引擎报错路径里的 steps 下标可以直接定位到积木。
 */

export type ActionItem =
  | { kind: 'action'; name: string; count: number }
  | { kind: 'group'; items: ActionItem[]; times: number };

export type Step =
  | { kind: 'actor'; actor: string; items: ActionItem[] }
  | { kind: 'wait'; seconds: number }
  | { kind: 'pickup'; element: string }
  | { kind: 'repeat'; times: number; steps: Step[] };

export interface Rotation {
  name: string;
  repeat: number;
  steps: Step[];
}

export interface Plan {
  rotations: Rotation[];
}

// ---- 引擎格式（configs/battle/sequence.json） ----

export type EngineStep =
  | { actor: string; actions: string[] }
  | { wait_seconds: number }
  | { pick_up_crystallize: string }
  | { repeat: number; steps: EngineStep[] };

export interface EngineSequence {
  rotations: { name?: string; repeat?: number; steps: EngineStep[] }[];
}

/** 展开计数和分组；path 是每个动作在 items 树里的下标路径。 */
export function expandItems(items: ActionItem[], prefix: number[] = []): { name: string; path: number[] }[] {
  const out: { name: string; path: number[] }[] = [];
  items.forEach((item, index) => {
    const path = [...prefix, index];
    if (item.kind === 'action') {
      for (let i = 0; i < item.count; i++) out.push({ name: item.name, path });
    } else {
      const inner = expandItems(item.items, path);
      for (let i = 0; i < item.times; i++) out.push(...inner);
    }
  });
  return out;
}

export function countActions(items: ActionItem[]): number {
  return expandItems(items).length;
}

function sameBlock(actions: string[], a: number, b: number, length: number): boolean {
  for (let i = 0; i < length; i++) if (actions[a + i] !== actions[b + i]) return false;
  return true;
}

/**
 * 把扁平动作列表压缩成计数和分组，例如 N,N,D,N,N,D,N,N,Q → [N:2, D]:2, N:2, Q。
 * 每个位置选覆盖动作最多的重复块（块长 1–6），覆盖相同时取较短的块。
 */
export function compressActions(actions: string[]): ActionItem[] {
  const items: ActionItem[] = [];
  let i = 0;
  while (i < actions.length) {
    let best = { length: 1, times: 1 };
    for (let length = 1; length <= 6 && i + length * 2 <= actions.length; length++) {
      let times = 1;
      while (i + length * (times + 1) <= actions.length && sameBlock(actions, i, i + length * times, length)) times++;
      if (times >= 2 && length * times > best.length * best.times) best = { length, times };
    }
    if (best.length === 1) {
      items.push({ kind: 'action', name: actions[i], count: best.times });
    } else {
      items.push({ kind: 'group', items: compressActions(actions.slice(i, i + best.length)), times: best.times });
    }
    i += best.length * best.times;
  }
  return items;
}

function stepFromEngine(step: EngineStep): Step {
  if ('actor' in step) return { kind: 'actor', actor: step.actor, items: compressActions(step.actions) };
  if ('wait_seconds' in step) return { kind: 'wait', seconds: step.wait_seconds };
  if ('pick_up_crystallize' in step) return { kind: 'pickup', element: step.pick_up_crystallize };
  return { kind: 'repeat', times: step.repeat, steps: step.steps.map(stepFromEngine) };
}

export function planFromEngine(sequence: EngineSequence): Plan {
  return {
    rotations: sequence.rotations.map((rotation) => ({
      name: rotation.name ?? '',
      repeat: rotation.repeat ?? 1,
      steps: rotation.steps.map(stepFromEngine),
    })),
  };
}

function stepToEngine(step: Step): EngineStep {
  switch (step.kind) {
    case 'actor':
      return { actor: step.actor, actions: expandItems(step.items).map((a) => a.name) };
    case 'wait':
      return { wait_seconds: step.seconds };
    case 'pickup':
      return { pick_up_crystallize: step.element };
    case 'repeat':
      return { repeat: step.times, steps: step.steps.map(stepToEngine) };
  }
}

export function planToEngine(plan: Plan): EngineSequence {
  return {
    rotations: plan.rotations.map((rotation) => ({
      name: rotation.name,
      repeat: rotation.repeat,
      steps: rotation.steps.map(stepToEngine),
    })),
  };
}

export interface PlanIssue {
  rotation: number;
  steps: number[];
  message: string;
}

/** 提交前的检查：引擎会拒绝的空步骤、不在队伍里的角色等，在积木上直接标出来。 */
export function validatePlan(plan: Plan, party: string[]): PlanIssue[] {
  const issues: PlanIssue[] = [];
  if (!plan.rotations.length) issues.push({ rotation: 0, steps: [], message: '手法还是空的，先添加一步。' });
  const walk = (steps: Step[], rotation: number, prefix: number[]) => {
    if (!steps.length) issues.push({ rotation, steps: prefix, message: '这一段还没有内容。' });
    steps.forEach((step, index) => {
      const path = [...prefix, index];
      if (step.kind === 'actor') {
        if (!party.includes(step.actor)) issues.push({ rotation, steps: path, message: '这个角色已经不在队伍里了。' });
        if (!step.items.length) issues.push({ rotation, steps: path, message: '这一步还没有动作。' });
      } else if (step.kind === 'repeat') {
        walk(step.steps, rotation, path);
      }
    });
  };
  plan.rotations.forEach((rotation, index) => walk(rotation.steps, index, []));
  return issues;
}

export interface PlanLocation {
  rotation: number;
  steps: number[];
  /** 出错动作在 items 树里的路径（引擎报的是展开后的下标）。 */
  item?: number[];
}

/** 把引擎报错路径（sequence#/rotations/0/repeat[1]/steps/3/actions/7）换成积木位置。 */
export function locateEnginePath(plan: Plan, path: string | null | undefined): PlanLocation | null {
  if (!path) return null;
  const rotationMatch = /rotations\/(\d+)/.exec(path);
  if (!rotationMatch) return null;
  const rotation = Number(rotationMatch[1]);
  const steps = [...path.matchAll(/steps\/(\d+)/g)].map((m) => Number(m[1]));
  const actionMatch = /actions\/(\d+)/.exec(path);
  const location: PlanLocation = { rotation, steps };
  if (actionMatch) {
    const step = getStep(plan, rotation, steps);
    if (step?.kind === 'actor') location.item = expandItems(step.items)[Number(actionMatch[1])]?.path;
  }
  return location;
}

export function getStep(plan: Plan, rotation: number, path: number[]): Step | undefined {
  let steps: Step[] | undefined = plan.rotations[rotation]?.steps;
  let step: Step | undefined;
  for (const index of path) {
    step = steps?.[index];
    if (!step) return undefined;
    steps = step.kind === 'repeat' ? step.steps : undefined;
  }
  return step;
}

/** 角色换人时，手法里的旧角色一并换成新角色。 */
export function renameActor(plan: Plan, from: string, to: string): Plan {
  const rename = (steps: Step[]): Step[] =>
    steps.map((step) => {
      if (step.kind === 'actor' && step.actor === from) return { ...step, actor: to };
      if (step.kind === 'repeat') return { ...step, steps: rename(step.steps) };
      return step;
    });
  return { rotations: plan.rotations.map((r) => ({ ...r, steps: rename(r.steps) })) };
}

// ---- 积木编辑：复制、插入、成组、移动 ----

/** 动作树或步骤树里的下标路径。作为插入位置时，最后一位可以等于所在列表的长度（表示末尾）。 */
export type Path = number[];
export const samePath = (a?: Path, b?: Path) => !!a && !!b && a.length === b.length && a.every((v, i) => v === b[i]);

/** 在 index 处插入（index 等于长度时追加），返回新数组。 */
export function insertAt<T>(list: readonly T[], index: number, ...values: T[]): T[] {
  return [...list.slice(0, index), ...values, ...list.slice(index)];
}

/** 深拷贝一步（连同重复段里的子步骤、动作的括号组），复制出的积木与原来的互不影响。 */
export function cloneStep(step: Step): Step {
  return structuredClone(step);
}

export function cloneItem(item: ActionItem): ActionItem {
  return structuredClone(item);
}

/** 改写 container 指向的步骤列表：空路径是整个循环，否则是那个重复段里的步骤。 */
export function updateSteps(steps: Step[], container: Path, fn: (steps: Step[]) => Step[]): Step[] {
  if (!container.length) return fn(steps);
  const [head, ...rest] = container;
  return steps.map((step, i) => (i === head && step.kind === 'repeat' ? { ...step, steps: updateSteps(step.steps, rest, fn) } : step));
}

/** 改写 parent 指向的动作列表：空路径是这一步的全部动作，否则是那个括号组里的动作。 */
export function updateItemList(items: ActionItem[], parent: Path, fn: (items: ActionItem[]) => ActionItem[]): ActionItem[] {
  if (!parent.length) return fn(items);
  const [head, ...rest] = parent;
  return items.map((item, i) => (i === head && item.kind === 'group' ? { ...item, items: updateItemList(item.items, rest, fn) } : item));
}

/** 把 path 指向的动作（或括号组）换成 fn 返回的若干个。 */
export function updateItem(items: ActionItem[], path: Path, fn: (item: ActionItem) => ActionItem[]): ActionItem[] {
  const index = path[path.length - 1];
  return updateItemList(items, path.slice(0, -1), (list) => list.flatMap((item, i) => (i === index ? fn(item) : [item])));
}

/**
 * 在 at 处插入一个动作 name；前一个动作正好同名时只把它的次数加 1。
 * 返回新的列表和插入后的同一个缝隙（在新动作后面），方便接着往这里插。
 */
export function insertAction(items: ActionItem[], at: Path, name: string): { items: ActionItem[]; next: Path } {
  const parent = at.slice(0, -1);
  const index = at[at.length - 1];
  let next = at;
  const result = updateItemList(items, parent, (list) => {
    const previous = list[index - 1];
    if (previous?.kind === 'action' && previous.name === name) {
      return list.map((item, i) => (i === index - 1 ? { ...previous, count: previous.count + 1 } : item));
    }
    next = [...parent, index + 1];
    return insertAt(list, index, { kind: 'action', name, count: 1 });
  });
  return { items: result, next };
}

/** a、b 两个动作框住的一段：提到两者共同的那一层，parent 层里的第 from 到 to 个。 */
export function itemRange(a: Path, b: Path): { parent: Path; from: number; to: number } {
  let depth = 0;
  while (depth < a.length - 1 && depth < b.length - 1 && a[depth] === b[depth]) depth++;
  return { parent: a.slice(0, depth), from: Math.min(a[depth], b[depth]), to: Math.max(a[depth], b[depth]) };
}

/**
 * 把 a 到 b 的一段动作包成重复 times 次的括号组，返回新的列表和这一组的路径。
 * 这一段只有一个动作（或一组），或者正好是一整组时，它本来就有次数可改，不再套一层，列表原样返回。
 */
export function wrapRange(items: ActionItem[], a: Path, b: Path, times = 2): { items: ActionItem[]; path: Path } {
  const { parent, from, to } = itemRange(a, b);
  if (from === to) return { items, path: [...parent, from] };
  let whole = false;
  const wrapped = updateItemList(items, parent, (list) => {
    whole = parent.length > 0 && from === 0 && to === list.length - 1;
    return [...list.slice(0, from), { kind: 'group', items: list.slice(from, to + 1), times }, ...list.slice(to + 1)];
  });
  return whole ? { items, path: parent } : { items: wrapped, path: [...parent, from] };
}

/**
 * 把 path 指向的动作（或括号组）和同一层里前一个（delta=-1）或后一个（delta=1）对调。
 * 只在同一层里移动，不会移进或移出括号组；到头时原样返回。返回新的列表和它移动后的路径。
 */
export function moveItem(items: ActionItem[], path: number[], delta: -1 | 1): { items: ActionItem[]; path: number[] } {
  const [head, ...rest] = path;
  if (rest.length) {
    const group = items[head];
    if (group?.kind !== 'group') return { items, path };
    const inner = moveItem(group.items, rest, delta);
    return { items: items.map((item, i) => (i === head ? { ...group, items: inner.items } : item)), path: [head, ...inner.path] };
  }
  const to = head + delta;
  if (head < 0 || head >= items.length || to < 0 || to >= items.length) return { items, path };
  const copy = [...items];
  [copy[head], copy[to]] = [copy[to], copy[head]];
  return { items: copy, path: [to] };
}

/** 某一步在手法里的位置；作为落点时，steps 的最后一位是缝隙的下标。 */
export interface StepPlace {
  rotation: number;
  steps: Path;
}
/** 某个动作（或括号组）的位置；作为落点时，item 的最后一位是缝隙的下标。 */
export interface ItemPlace extends StepPlace {
  item: Path;
}

const startsWith = (path: Path, prefix: Path) => prefix.every((v, i) => path[i] === v);
/** 落在自己两侧的缝隙里或自己内部：等于没动。 */
const staysPut = (from: Path, to: Path) =>
  (to.length > from.length && startsWith(to, from)) ||
  samePath(from, to) ||
  samePath([...from.slice(0, -1), from[from.length - 1] + 1], to);

const editRotation = (plan: Plan, index: number, fn: (steps: Step[]) => Step[]): Plan => ({
  rotations: plan.rotations.map((r, i) => (i === index ? { ...r, steps: fn(r.steps) } : r)),
});

/**
 * 把一步移到 to 这个缝隙，可以进出重复段、跨循环。重复段不能放进重复段。移动不成立或等于没动时原样返回 plan。
 * 先在原处留一个占位，落点的下标就不受移走影响，最后再去掉占位。
 */
export function moveStep(plan: Plan, from: StepPlace, to: StepPlace): Plan {
  const step = getStep(plan, from.rotation, from.steps);
  if (!step || (step.kind === 'repeat' && to.steps.length > 1)) return plan;
  if (from.rotation === to.rotation && staysPut(from.steps, to.steps)) return plan;
  const hole: Step = { kind: 'wait', seconds: 0 };
  const removeHole = (steps: Step[]): Step[] =>
    steps.filter((s) => s !== hole).map((s) => (s.kind === 'repeat' ? { ...s, steps: removeHole(s.steps) } : s));
  const last = (path: Path) => path[path.length - 1];
  const emptied = editRotation(plan, from.rotation, (steps) =>
    updateSteps(steps, from.steps.slice(0, -1), (list) => list.map((s, i) => (i === last(from.steps) ? hole : s))));
  const placed = editRotation(emptied, to.rotation, (steps) =>
    updateSteps(steps, to.steps.slice(0, -1), (list) => insertAt(list, last(to.steps), step)));
  return editRotation(placed, from.rotation, removeHole);
}

/**
 * 把一个动作（或括号组）移到 to 这个缝隙，可以进出括号组，也可以移到同一角色的其他步骤。
 * 移走后空掉的括号组一并去掉。移动不成立或等于没动时原样返回 plan。
 */
export function moveAction(plan: Plan, from: ItemPlace, to: ItemPlace): Plan {
  const source = getStep(plan, from.rotation, from.steps);
  const target = getStep(plan, to.rotation, to.steps);
  if (source?.kind !== 'actor' || target?.kind !== 'actor' || source.actor !== target.actor) return plan;
  if (source === target && staysPut(from.item, to.item)) return plan;
  const hole: ActionItem = { kind: 'action', name: '', count: 0 };
  let moved: ActionItem | undefined;
  const removeHole = (items: ActionItem[]): ActionItem[] =>
    items.flatMap((item): ActionItem[] => {
      if (item === hole) return [];
      if (item.kind === 'action') return [item];
      const inner = removeHole(item.items);
      return inner.length ? [{ ...item, items: inner }] : [];
    });
  const editItems = (current: Plan, place: StepPlace, fn: (items: ActionItem[]) => ActionItem[]): Plan =>
    editRotation(current, place.rotation, (steps) =>
      updateSteps(steps, place.steps.slice(0, -1), (list) =>
        list.map((s, i) => (i === place.steps[place.steps.length - 1] && s.kind === 'actor' ? { ...s, items: fn(s.items) } : s))));
  const emptied = editItems(plan, from, (items) => updateItem(items, from.item, (item) => { moved = item; return [hole]; }));
  if (!moved) return plan;
  const item = moved;
  const placed = editItems(emptied, to, (items) =>
    updateItemList(items, to.item.slice(0, -1), (list) => insertAt(list, to.item[to.item.length - 1], item)));
  return editItems(placed, from, removeHole);
}

/** 手法里第一个出手的角色（展开重复段后的第一个角色步骤）；没有角色步骤时返回 undefined。 */
export function firstActor(plan: Plan): string | undefined {
  const search = (steps: Step[]): string | undefined => {
    for (const step of steps) {
      if (step.kind === 'actor') return step.actor;
      if (step.kind === 'repeat' && step.times > 0) {
        const found = search(step.steps);
        if (found) return found;
      }
    }
    return undefined;
  };
  for (const rotation of plan.rotations) {
    if (rotation.repeat < 1) continue;
    const found = search(rotation.steps);
    if (found) return found;
  }
  return undefined;
}

/** 按帧估算不了时长，这里只统计动作数，供标题栏显示。 */
export function planActionCount(plan: Plan): number {
  const count = (steps: Step[]): number =>
    steps.reduce((sum, step) => {
      if (step.kind === 'actor') return sum + countActions(step.items);
      if (step.kind === 'repeat') return sum + count(step.steps) * step.times;
      return sum;
    }, 0);
  return plan.rotations.reduce((sum, r) => sum + count(r.steps) * r.repeat, 0);
}
