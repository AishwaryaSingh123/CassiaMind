export interface GazePoint {
  x: number;
  y: number;
  timestamp: number;
}

export class EyeTrackingController {
  private mode: 'tobii' | 'webgazer' | 'none' = 'none';
  private tracking = false;
  private gazeHistory: GazePoint[] = [];

  constructor() {
    this.detectHardware();
  }

  /**
   * TECHNICAL: Detects hardware capabilities on connection startup.
   * PLAIN ENGLISH: Checks if professional eye tracking gear or a standard webcam is connected.
   */
  private detectHardware(): void {
    // Mock Tobii checking via navigator or window flag
    const hasTobiiHardware = (window as any).TobiiSDK !== undefined;
    
    if (hasTobiiHardware) {
      this.mode = 'tobii';
    } else if (navigator.mediaDevices && typeof navigator.mediaDevices.getUserMedia === 'function') {
      this.mode = 'webgazer';
    } else {
      this.mode = 'none';
    }
  }

  /**
   * TECHNICAL: Initializes WebGazer validation script or Tobii interface.
   * PLAIN ENGLISH: Activates tracking systems to follow where your eyes look.
   */
  public startTracking(): boolean {
    if (this.mode === 'none') {
      return false;
    }
    
    this.tracking = true;
    this.gazeHistory = [];

    if (this.mode === 'webgazer') {
      // Mock WebGazer listener setup
      (window as any).webgazer?.setGazeListener((data: any) => {
        if (data && this.tracking) {
          this.logGazePoint(data.x, data.y);
        }
      }).begin();
    } else if (this.mode === 'tobii') {
      // Mock Tobii hardware listener setup
      (window as any).TobiiSDK?.start((x: number, y: number) => {
        if (this.tracking) {
          this.logGazePoint(x, y);
        }
      });
    }

    return true;
  }

  /**
   * TECHNICAL: Stops active listener loops.
   * PLAIN ENGLISH: Halts gaze coordinate logging.
   */
  public stopTracking(): void {
    this.tracking = false;
    if (this.mode === 'webgazer') {
      (window as any).webgazer?.end();
    } else if (this.mode === 'tobii') {
      (window as any).TobiiSDK?.stop();
    }
  }

  private logGazePoint(x: number, y: number): void {
    this.gazeHistory.push({
      x,
      y,
      timestamp: Date.now(),
    });
  }

  public getGazeHistory(): GazePoint[] {
    return this.gazeHistory;
  }

  public getTrackingMode(): 'tobii' | 'webgazer' | 'none' {
    return this.mode;
  }
}
