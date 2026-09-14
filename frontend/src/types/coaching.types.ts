/**
 * TECHNICAL: Type interfaces for Gemini multi-agent coaching queries, post-game reviews,
 * archetype classifications, and cognitive blind spot statistics.
 *
 * PLAIN ENGLISH: Data definitions for asking the AI coach for advice, receiving game evaluations,
 * and storing your playing style / weaknesses profile.
 */

export type PlayerArchetypeId =
  | 'attacker'
  | 'positional'
  | 'tactical'
  | 'universal'
  | 'endgame_specialist';

export interface PlayerArchetype {
  archetypeId: PlayerArchetypeId;
  name: string;
  description: string;
  primaryCoach: string;
  recommendedMovesStyle: string;
}

export interface BlindSpot {
  patternId: string;
  title: string;
  description: string;
  frequencyScore: number;
  sampleFen?: string;
  suggestedFocusArea: string;
}

export interface CoachingRequest {
  gameId?: string;
  userId: string;
  moveNumber?: number;
  userFen?: string;
  prompt: string;
  archetype?: PlayerArchetypeId;
}

export interface MoveRecommendation {
  suggestedMoveSAN: string;
  rationale: string;
  evaluationDelta: number;
}

export interface CoachingResponse {
  reviewId: string;
  summary: string;
  recommendation: MoveRecommendation;
  championVoiceQuote?: string;
  voiceAudioUrl?: string;
}
