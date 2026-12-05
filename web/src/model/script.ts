/**
 * 手法的文本写法（接近 gcsim）：
 *
 *   rotation "三轮队伍循环" repeat 3 {
 *     furina skill, burst;
 *     skirk skill, [attack:2, dash]:2, burst;
 *     repeat 2 {
 *       skirk attack:3, walk_30;
 *     }
 *     wait 2.5s;
 *     pickup any;
 *   }
 *
 * - 一行一个角色的动作，以分号结束；角色写英文键或中文名。
 * - `动作:N` 表示连续 N 次，`[...]:N` 表示这一段重复 N 次；`attack` = normal，`charge` = charged_attack。
 * - 动作参数照引擎写法紧跟在动作名后，例如 `charged_attack[hold=45]`；`walk_60` 表示走 60 帧。
 * - 最外层的 `repeat N { }` 也可以代替 `rotation`；块外的语句自成一个循环。`#` 或 `//` 之后是注释。
 */
import type { ActionItem, Plan, Rotation, Step } from './rotation';

const ALIASES: Record<string, string> = { attack: 'normal', charge: 'charged_attack' };
const PRINT_ALIASES: Record<string, string> = { normal: 'attack', charged_attack: 'charge' };

export class ScriptError extends Error {
  constructor(
    message: string,
    public line: number,
    public column: number,
  ) {
    super(`第 ${line} 行：${message}`);
  }
}

type TokenType = 'word' | 'number' | 'string' | 'punct' | 'end';
interface Token {
  type: TokenType;
  value: string;
  line: number;
  column: number;
}

function tokenize(source: string): Token[] {
  const tokens: Token[] = [];
  let line = 1;
  let lineStart = 0;
  let i = 0;
  while (i < source.length) {
    const ch = source[i];
    const column = i - lineStart + 1;
    if (ch === '\n') {
      line++;
      i++;
      lineStart = i;
      continue;
    }
    if (/\s/.test(ch)) {
      i++;
      continue;
    }
    if (ch === '#' || (ch === '/' && source[i + 1] === '/')) {
      while (i < source.length && source[i] !== '\n') i++;
      continue;
    }
    if (ch === '"') {
      const end = source.indexOf('"', i + 1);
      const newline = source.indexOf('\n', i + 1);
      if (end < 0 || (newline >= 0 && newline < end)) throw new ScriptError('引号没有配对', line, column);
      tokens.push({ type: 'string', value: source.slice(i + 1, end), line, column });
      i = end + 1;
      continue;
    }
    const number = /^\d+(?:\.\d+)?/.exec(source.slice(i));
    if (number) {
      tokens.push({ type: 'number', value: number[0], line, column });
      i += number[0].length;
      continue;
    }
    // 动作名、角色名（含中文）；参数方括号紧跟在名字后面时属于同一个词。
    const word = /^[\p{L}_][\p{L}\p{N}_]*/u.exec(source.slice(i));
    if (word) {
      let value = word[0];
      i += value.length;
      if (source[i] === '[') {
        const end = source.indexOf(']', i);
        if (end < 0) throw new ScriptError(`「${value}[」的方括号没有配对`, line, column);
        value += source.slice(i, end + 1);
        i = end + 1;
      }
      tokens.push({ type: 'word', value, line, column });
      continue;
    }
    if ('{}[],;:'.includes(ch)) {
      tokens.push({ type: 'punct', value: ch, line, column });
      i++;
      continue;
    }
    throw new ScriptError(`看不懂的字符「${ch}」`, line, column);
  }
  tokens.push({ type: 'end', value: '', line, column: i - lineStart + 1 });
  return tokens;
}

export interface ParseContext {
  /** 角色别名（英文键、中文名，均可）到英文键。 */
  actors: Map<string, string>;
}

export function parseScript(source: string, context: ParseContext): Plan {
  const tokens = tokenize(source);
  let pos = 0;
  const peek = () => tokens[pos];
  const next = () => tokens[pos++];
  const describe = (t: Token) => (t.type === 'end' ? '结尾' : `「${t.value}」`);
  const fail = (message: string, t: Token = peek()): never => {
    throw new ScriptError(message, t.line, t.column);
  };
  const isPunct = (value: string, t = peek()) => t.type === 'punct' && t.value === value;
  const isWord = (value: string, t = peek()) => t.type === 'word' && t.value === value;
  const expect = (value: string, hint: string) => {
    if (!isPunct(value)) fail(`${hint}，这里是${describe(peek())}`);
    next();
  };
  const positiveInt = (what: string): number => {
    const t = peek();
    if (t.type !== 'number' || !/^\d+$/.test(t.value) || Number(t.value) < 1) fail(`${what}要写正整数`);
    next();
    return Number(t.value);
  };

  function parseItems(closing: string | null): ActionItem[] {
    const items: ActionItem[] = [];
    for (;;) {
      const t = peek();
      let item: ActionItem;
      if (isPunct('[')) {
        next();
        item = { kind: 'group', items: parseItems(']'), times: 1 };
        expect(']', '方括号没有配对');
      } else if (t.type === 'word') {
        next();
        item = { kind: 'action', name: ALIASES[t.value] ?? t.value, count: 1 };
      } else {
        return fail(`这里应该写动作，却是${describe(t)}`);
      }
      if (isPunct(':')) {
        next();
        const times = positiveInt('次数');
        if (item.kind === 'action') item.count = times;
        else item.times = times;
      }
      items.push(item);
      if (isPunct(',')) {
        next();
        continue;
      }
      if (closing === null ? isPunct(';') : isPunct(closing)) return items;
      return fail(closing === null ? `动作之间用逗号分隔，一行以分号结束（这里是${describe(peek())}）` : `缺少「${closing}」`);
    }
  }

  function parseStatement(): Step {
    const t = peek();
    if (isWord('wait')) {
      next();
      const amount = peek();
      if (amount.type !== 'number') fail('wait 后面写秒数，例如 wait 2.5s;');
      next();
      if (isWord('s')) next();
      expect(';', 'wait 语句以分号结束');
      return { kind: 'wait', seconds: Number(amount.value) };
    }
    if (isWord('pickup')) {
      next();
      const element = peek();
      if (element.type !== 'word' || !['any', 'pyro', 'hydro', 'electro', 'cryo'].includes(element.value)) {
        fail('pickup 后面写 any、pyro、hydro、electro 或 cryo');
      }
      next();
      expect(';', 'pickup 语句以分号结束');
      return { kind: 'pickup', element: element.value };
    }
    if (isWord('repeat')) {
      next();
      const times = positiveInt('重复次数');
      return { kind: 'repeat', times, steps: parseBlock() };
    }
    if (t.type === 'word') {
      next();
      const actor = context.actors.get(t.value) ?? context.actors.get(t.value.toLowerCase());
      if (!actor) fail(`队伍里没有「${t.value}」`, t);
      const items = parseItems(null);
      next(); // ;
      return { kind: 'actor', actor: actor!, items };
    }
    return fail(`这里应该是角色名、wait、pickup 或 repeat，却是${describe(t)}`);
  }

  function parseBlock(): Step[] {
    expect('{', '这里缺少「{」');
    const steps: Step[] = [];
    while (!isPunct('}')) {
      if (peek().type === 'end') fail('大括号没有配对');
      steps.push(parseStatement());
    }
    next();
    return steps;
  }

  const rotations: Rotation[] = [];
  let loose: Rotation | null = null;
  while (peek().type !== 'end') {
    if (isWord('rotation')) {
      next();
      loose = null;
      let name = '';
      let repeat = 1;
      if (peek().type === 'string') name = next().value;
      if (isWord('repeat')) {
        next();
        repeat = positiveInt('重复次数');
      }
      rotations.push({ name, repeat, steps: parseBlock() });
    } else if (isWord('repeat') && tokens[pos + 2] && isPunct('{', tokens[pos + 2])) {
      next();
      const repeat = positiveInt('重复次数');
      loose = null;
      rotations.push({ name: '', repeat, steps: parseBlock() });
    } else {
      if (!loose) {
        loose = { name: '', repeat: 1, steps: [] };
        rotations.push(loose);
      }
      loose.steps.push(parseStatement());
    }
  }
  return { rotations };
}

function formatItem(item: ActionItem): string {
  if (item.kind === 'action') {
    const name = PRINT_ALIASES[item.name] ?? item.name;
    return item.count > 1 ? `${name}:${item.count}` : name;
  }
  const inner = `[${item.items.map(formatItem).join(', ')}]`;
  return item.times > 1 ? `${inner}:${item.times}` : inner;
}

const LINE_WIDTH = 72;

/** 动作太多时按逗号折行，续行与第一个动作对齐。 */
function formatItems(items: ActionItem[], indent: number): string {
  const lines: string[] = [];
  let line = '';
  for (const [index, text] of items.map(formatItem).entries()) {
    const piece = index < items.length - 1 ? `${text},` : text;
    if (line && indent + line.length + 1 + piece.length > LINE_WIDTH) {
      lines.push(line);
      line = piece;
    } else {
      line = line ? `${line} ${piece}` : piece;
    }
  }
  lines.push(line);
  return lines.join('\n' + ' '.repeat(indent));
}

function formatSteps(steps: Step[], indent: string): string[] {
  const lines: string[] = [];
  const width = Math.max(0, ...steps.map((s) => (s.kind === 'actor' ? s.actor.length : 0)));
  for (const step of steps) {
    switch (step.kind) {
      case 'actor':
        lines.push(`${indent}${step.actor.padEnd(width)} ${formatItems(step.items, indent.length + width + 1)};`);
        break;
      case 'wait':
        lines.push(`${indent}wait ${step.seconds}s;`);
        break;
      case 'pickup':
        lines.push(`${indent}pickup ${step.element};`);
        break;
      case 'repeat':
        lines.push(`${indent}repeat ${step.times} {`, ...formatSteps(step.steps, indent + '  '), `${indent}}`);
        break;
    }
  }
  return lines;
}

export function printScript(plan: Plan): string {
  return plan.rotations
    .map((rotation) => {
      const head = rotation.name
        ? `rotation ${JSON.stringify(rotation.name)}${rotation.repeat > 1 ? ` repeat ${rotation.repeat}` : ''} {`
        : rotation.repeat > 1
          ? `repeat ${rotation.repeat} {`
          : 'rotation {';
      return [head, ...formatSteps(rotation.steps, '  '), '}'].join('\n');
    })
    .join('\n\n');
}
