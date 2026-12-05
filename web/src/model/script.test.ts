import { describe, expect, it } from 'vitest';
import sequence from '../../../configs/battle/sequence.json';
import { compressActions, expandItems, locateEnginePath, planFromEngine, planToEngine, type EngineSequence } from './rotation';
import { parseScript, printScript, ScriptError } from './script';

const context = {
  actors: new Map([
    ['furina', 'furina'], ['芙宁娜', 'furina'], ['escoffier', 'escoffier'], ['爱可菲', 'escoffier'],
    ['vodyanitsa', 'vodyanitsa'], ['skirk', 'skirk'], ['丝柯克', 'skirk'],
  ]),
};

describe('compressActions', () => {
  it('finds repeated blocks', () => {
    const items = compressActions(['skill', 'normal', 'normal', 'dash', 'normal', 'normal', 'dash', 'normal', 'normal', 'burst']);
    expect(items).toEqual([
      { kind: 'action', name: 'skill', count: 1 },
      { kind: 'group', times: 2, items: [{ kind: 'action', name: 'normal', count: 2 }, { kind: 'action', name: 'dash', count: 1 }] },
      { kind: 'action', name: 'normal', count: 2 },
      { kind: 'action', name: 'burst', count: 1 },
    ]);
  });

  it('round-trips through expansion', () => {
    const actions = ['a', 'b', 'a', 'b', 'a', 'b', 'c', 'c', 'c', 'd', 'a'];
    expect(expandItems(compressActions(actions)).map((a) => a.name)).toEqual(actions);
  });
});

describe('script', () => {
  it('round-trips the example sequence', () => {
    const plan = planFromEngine(sequence as EngineSequence);
    const text = printScript(plan);
    expect(text).toContain('rotation "三轮队伍循环" repeat 3 {');
    expect(text).toContain('skirk      skill, [attack:2, dash]:2, attack:2, burst');
    expect(Math.max(...text.split('\n').map((line) => line.length))).toBeLessThanOrEqual(72);
    const reparsed = parseScript(text, context);
    expect(reparsed).toEqual(plan);
    expect(planToEngine(reparsed)).toEqual(planToEngine(plan));
    const original = (sequence as EngineSequence).rotations[0].steps;
    expect(planToEngine(reparsed).rotations[0].steps).toEqual(original);
  });

  it('accepts the short forms', () => {
    const plan = parseScript(
      `# 注释
      repeat 2 {
        芙宁娜 skill, burst;   // 中文名
        skirk charge, charged_attack[hold=45], walk_30;
        repeat 3 { skirk [attack:2, dash]:2; }
        wait 1.5s;
        pickup any;
      }`,
      context,
    );
    expect(plan.rotations).toHaveLength(1);
    const engine = planToEngine(plan).rotations[0];
    expect(engine.repeat).toBe(2);
    expect(engine.steps).toEqual([
      { actor: 'furina', actions: ['skill', 'burst'] },
      { actor: 'skirk', actions: ['charged_attack', 'charged_attack[hold=45]', 'walk_30'] },
      { repeat: 3, steps: [{ actor: 'skirk', actions: ['normal', 'normal', 'dash', 'normal', 'normal', 'dash'] }] },
      { wait_seconds: 1.5 },
      { pick_up_crystallize: 'any' },
    ]);
  });

  it('collects loose statements into one rotation', () => {
    const plan = parseScript('furina skill;\nwait 2;', context);
    expect(planToEngine(plan)).toEqual({ rotations: [{ name: '', repeat: 1, steps: [{ actor: 'furina', actions: ['skill'] }, { wait_seconds: 2 }] }] });
  });

  it('reports errors with line numbers', () => {
    const cases: [string, RegExp][] = [
      ['furina skill burst;', /第 1 行：动作之间用逗号分隔/],
      ['rotation {\n  nahida skill;\n}', /第 2 行：队伍里没有「nahida」/],
      ['rotation {\n  furina skill;\n', /大括号没有配对/],
      ['furina [skill, burst;', /缺少「]」/],
      ['furina skill:0;', /次数要写正整数/],
      ['wait;', /wait 后面写秒数/],
    ];
    for (const [source, message] of cases) {
      expect(() => parseScript(source, context)).toThrow(ScriptError);
      expect(() => parseScript(source, context)).toThrow(message);
    }
  });
});

describe('locateEnginePath', () => {
  it('maps expanded action indices back to items', () => {
    const plan = parseScript('rotation repeat 2 { furina skill; repeat 2 { skirk skill, [attack:2, dash]:2, burst; } }', context);
    expect(locateEnginePath(plan, 'sequence#/rotations/0/repeat[1]/steps/1/repeat[0]/steps/0/actions/5')).toEqual({
      rotation: 0,
      steps: [1, 0],
      item: [1, 0],
    });
    expect(locateEnginePath(plan, 'sequence#/rotations/0/repeat[0]/steps/1/repeat[1]/steps/0/actions/7')).toEqual({
      rotation: 0,
      steps: [1, 0],
      item: [2],
    });
    expect(locateEnginePath(plan, null)).toBeNull();
  });
});
