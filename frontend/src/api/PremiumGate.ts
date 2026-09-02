export class PremiumGate {
  private premiumMode = false;

  constructor() {
    this.detectPremiumMode();
  }

  /**
   * TECHNICAL: Detects premium payload status flags from environmental config mock hooks.
   * PLAIN ENGLISH: Configures whether paywalled checks are active (default is free mode for developers).
   */
  private detectPremiumMode(): void {
    // In dev: default is false. If window payload sets PREMIUM_MODE, respect it.
    const modeFlag = (window as any).PREMIUM_MODE;
    this.premiumMode = modeFlag === true || modeFlag === 'true';
  }

  /**
   * TECHNICAL: Evaluates validation rules checks against target feature IDs.
   * PLAIN ENGLISH: Determines if the user is allowed to access specific paywalled options.
   */
  public isFeatureUnlocked(featureId: string): boolean {
    // Standard paywall rule matrix from Section 10 of BIBLE
    const premiumFeatures = [
      'ai-coaching',
      'blind-spot-profile',
      'sparring-bot',
      'archetype-system',
      'eye-tracking',
      'targeted-puzzles',
      'create-room',
      'opening-tree',
      'webrtc-voice',
      'face-analysis',
    ];

    if (!this.premiumMode) {
      // If PREMIUM_MODE=false, all features are unlocked (Rule 9: free during development)
      return true;
    }

    // If PREMIUM_MODE=true, paywalled features return false unless user has paid subscription flag
    const isPremiumFeature = premiumFeatures.includes(featureId);
    if (isPremiumFeature) {
      const isSubscribed = localStorage.getItem('is_subscribed') === 'true';
      return isSubscribed;
    }

    return true;
  }

  public setDevPremiumMode(active: boolean): void {
    this.premiumMode = active;
  }
}
