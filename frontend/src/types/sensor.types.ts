/**
 * TECHNICAL: Type interfaces for WebGazer / Tobii gaze tracking data, MediaPipe face mesh
 * stress metrics, and user sensor consent models.
 *
 * PLAIN ENGLISH: Data formats for tracking where your eyes look on the board, measuring
 * your stress levels from facial markers, and recording your privacy permissions.
 */

export interface FaceScoreData {
  blinkRate: number;
  stressScore: number;
  focusScore: number;
  timestamp: number;
}

export interface GazeData {
  x: number;
  y: number;
  square?: string;
  timestamp: number;
  durationMs: number;
}

export interface SensorConsent {
  faceAnalysisConsented: boolean;
  eyeTrackingConsented: boolean;
  timestamp: string;
}
