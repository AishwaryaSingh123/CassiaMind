import { Archetype, UserProfile } from '../types/user.types';

export interface QuizAnswer {
  questionId: number;
  score: 'attacker' | 'positional' | 'tactical' | 'universal' | 'endgame';
}

export class ArchetypeQuiz {
  /**
   * TECHNICAL: Calculates archetype distribution frequencies and computes primary/secondary profiles.
   * PLAIN ENGLISH: Processes your answers to determine what style of chess coach matches you best.
   */
  public calculateArchetype(answers: QuizAnswer[]): { primary: Archetype; secondary?: Archetype } {
    const tallies = {
      attacker: 0,
      positional: 0,
      tactical: 0,
      universal: 0,
      endgame: 0,
    };

    for (const ans of answers) {
      tallies[ans.score]++;
    }

    // Sort by frequency
    const sorted = Object.entries(tallies).sort((a, b) => b[1] - a[1]);
    
    const mapKeyToArchetype = (key: string): Archetype => {
      switch (key) {
        case 'attacker': return 'Attacker';
        case 'positional': return 'Positional';
        case 'tactical': return 'Tactical';
        case 'endgame': return 'Endgame Specialist';
        default: return 'Universal';
      }
    };

    const primary = mapKeyToArchetype(sorted[0][0]);
    const secondary = sorted[1][1] > 0 ? mapKeyToArchetype(sorted[1][0]) : undefined;

    return { primary, secondary };
  }

  /**
   * TECHNICAL: Updates session profile structures with computed quiz outcomes.
   * PLAIN ENGLISH: Saves your computed chess personality to your browser profile.
   */
  public saveQuizProfile(username: string, primary: Archetype, secondary?: Archetype): UserProfile {
    const profile: UserProfile = {
      username,
      elo: 1500,
      primaryArchetype: primary,
      secondaryArchetype: secondary,
      assignedCoach: primary === 'Attacker' ? 'Mikhail Tal (AI)' : 'Bobby Fischer (AI)',
    };
    
    localStorage.setItem('user_profile', JSON.stringify(profile));
    return profile;
  }
}
