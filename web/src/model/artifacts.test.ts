import { describe, expect, it } from 'vitest';
import { switchArtifactMode } from './artifacts';
import { engineTeam } from './team';
import type { Artifacts, Team } from './types';

const manual: Artifacts = {
  mode: 'manual',
  main_stats: { sands: 'energy_recharge', goblet: 'cryo_damage_bonus', circlet: 'crit_damage' },
  substats: { crit_rate: 26.4, crit_damage: 33 },
  sets: { goldentroupe: 4 },
};

describe('switchArtifactMode', () => {
  it('keeps each mode\'s values across switches', () => {
    const toTotals = switchArtifactMode(manual, undefined, 'totals');
    expect(toTotals.artifacts).toEqual({ mode: 'totals', total_stats: { flat_hp: 4780, flat_attack: 311 }, sets: { goldentroupe: 4 } });
    const edited: Artifacts = { mode: 'totals', total_stats: { flat_attack: 500 }, sets: { goldentroupe: 4 } };
    const back = switchArtifactMode(edited, toTotals.drafts, 'manual');
    expect(back.artifacts).toEqual(manual);
    const again = switchArtifactMode(back.artifacts, back.drafts, 'totals');
    expect(again.artifacts).toEqual(edited);
  });

  it('carries sets and main stats into the restored mode', () => {
    const toRolls = switchArtifactMode(manual, undefined, 'rolls');
    expect(toRolls.artifacts).toMatchObject({ mode: 'rolls', main_stats: manual.main_stats, total_rolls: 30 });
    const changed: Artifacts = { ...toRolls.artifacts, main_stats: { ...manual.main_stats, sands: 'attack_percent' }, sets: {} } as Artifacts;
    const back = switchArtifactMode(changed, toRolls.drafts, 'manual');
    expect(back.artifacts).toEqual({ ...manual, main_stats: { ...manual.main_stats, sands: 'attack_percent' }, sets: {} });
  });
});

describe('engineTeam', () => {
  it('drops web-only drafts', () => {
    const team: Team = { party: [{ character: { id: 'skirk' }, artifacts: manual, artifact_drafts: { manual } }] };
    expect(engineTeam(team).party[0]).toEqual({ character: { id: 'skirk' }, artifacts: manual });
    expect(team.party[0].artifact_drafts).toBeDefined();
  });
});
