export class ReconnectManager {
  private baseDelayMs: number;
  private maxDelayMs: number;
  private retryCount: number = 0;
  private timeoutId: number | null = null;

  constructor(baseDelayMs = 1000, maxDelayMs = 30000) {
    this.baseDelayMs = baseDelayMs;
    this.maxDelayMs = maxDelayMs;
  }

  /**
   * TECHNICAL: Schedules a reconnect action using an exponential delay.
   * PLAIN ENGLISH: Waits a bit longer with each retry before trying to reconnect to the server.
   */
  public scheduleReconnect(action: () => void): void {
    this.cancelScheduled();

    const delay = Math.min(
      this.baseDelayMs * Math.pow(2, this.retryCount),
      this.maxDelayMs
    );

    this.retryCount++;

    this.timeoutId = window.setTimeout(() => {
      this.timeoutId = null;
      action();
    }, delay);
  }

  /**
   * TECHNICAL: Resets retry counter when connection is successfully established.
   * PLAIN ENGLISH: Clears the retry count back to zero when we successfully connect.
   */
  public reset(): void {
    this.retryCount = 0;
    this.cancelScheduled();
  }

  /**
   * TECHNICAL: Clears any active scheduled connection timeouts.
   * PLAIN ENGLISH: Cancels any pending reconnection attempts.
   */
  public cancelScheduled(): void {
    if (this.timeoutId !== null) {
      window.clearTimeout(this.timeoutId);
      this.timeoutId = null;
    }
  }

  public getRetryCount(): number {
    return this.retryCount;
  }
}
