export type Archetype = 'Attacker' | 'Positional' | 'Tactical' | 'Universal' | 'Endgame Specialist';

export interface UserProfile {
  username: string;
  elo: number;
  primaryArchetype: Archetype;
  secondaryArchetype?: Archetype;
  assignedCoach: string;
}
