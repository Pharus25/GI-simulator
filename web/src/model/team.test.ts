import { describe, expect, it } from 'vitest';
import type { Plan } from './rotation';
import { leadIndex, runTeam } from './team';
import type { Team } from './types';

const team: Team = {
  active_index: 0,
  party: [{ character: { id: 'furina' } }, { character: { id: 'escoffier' } }, { character: { id: 'vodyanitsa' } }],
};
const plan = (steps: Plan['rotations'][number]['steps']): Plan => ({ rotations: [{ name: '', repeat: 1, steps }] });

describe('leadIndex', () => {
  it('follows the first actor, looking inside repeat groups', () => {
    expect(leadIndex(team, plan([{ kind: 'actor', actor: 'vodyanitsa', items: [] }]))).toBe(2);
    expect(leadIndex(team, plan([
      { kind: 'wait', seconds: 1 },
      { kind: 'repeat', times: 2, steps: [{ kind: 'actor', actor: 'escoffier', items: [] }] },
      { kind: 'actor', actor: 'vodyanitsa', items: [] },
    ]))).toBe(1);
  });

  it('falls back to the first member', () => {
    expect(leadIndex(team, plan([{ kind: 'wait', seconds: 1 }]))).toBe(0);
    expect(leadIndex(team, plan([{ kind: 'actor', actor: 'skirk', items: [] }]))).toBe(0);
  });

  it('sets active_index for the run', () => {
    expect(runTeam(team, plan([{ kind: 'actor', actor: 'vodyanitsa', items: [] }])).active_index).toBe(2);
  });
});
