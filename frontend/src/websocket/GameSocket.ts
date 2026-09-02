import { ReconnectManager } from './ReconnectManager';
import { MovePayload, GameState } from '../types/chess.types';

export class GameSocket {
  private socket: WebSocket | null = null;
  private url: string;
  private reconnectManager: ReconnectManager;
  private onMessageCallback: (state: GameState) => void;
  private onStatusChangeCallback: (status: 'connected' | 'disconnected' | 'connecting') => void;

  constructor(
    roomId: string,
    onMessage: (state: GameState) => void,
    onStatusChange: (status: 'connected' | 'disconnected' | 'connecting') => void
  ) {
    this.url = `ws://${window.location.host}/ws/game/${roomId}`;
    this.onMessageCallback = onMessage;
    this.onStatusChangeCallback = onStatusChange;
    this.reconnectManager = new ReconnectManager();
  }

  /**
   * TECHNICAL: Initializes WebSocket connection and registers network listeners.
   * PLAIN ENGLISH: Connects to the real-time game server to stream moves.
   */
  public connect(): void {
    this.onStatusChangeCallback('connecting');
    try {
      this.socket = new WebSocket(this.url);
      this.registerEvents();
    } catch {
      this.handleDisconnect();
    }
  }

  /**
   * TECHNICAL: Registers event listeners on the active WebSocket instance.
   * PLAIN ENGLISH: Hooks up actions for when the server sends a message or disconnects.
   */
  private registerEvents(): void {
    if (!this.socket) return;

    this.socket.onopen = () => {
      this.reconnectManager.reset();
      this.onStatusChangeCallback('connected');
    };

    this.socket.onmessage = (event) => {
      try {
        const state: GameState = JSON.parse(event.data);
        this.onMessageCallback(state);
      } catch {
        // Bad packet format
      }
    };

    this.socket.onclose = () => {
      this.handleDisconnect();
    };

    this.socket.onerror = () => {
      this.socket?.close();
    };
  }

  /**
   * TECHNICAL: Triggers reconnect scheduler on disconnect.
   * PLAIN ENGLISH: Alerts the app of disconnect and attempts reconnect.
   */
  private handleDisconnect(): void {
    this.onStatusChangeCallback('disconnected');
    this.reconnectManager.scheduleReconnect(() => this.connect());
  }

  /**
   * TECHNICAL: Broadcasts a move payload to the server.
   * PLAIN ENGLISH: Sends your chess move to the opponent and game monitors.
   */
  public sendMove(move: MovePayload): boolean {
    if (this.socket && this.socket.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(move));
      return true;
    }
    return false;
  }

  /**
   * TECHNICAL: Closes connection and cleans reconnect scheduler.
   * PLAIN ENGLISH: Exits the game cleanly and closes connections.
   */
  public disconnect(): void {
    this.reconnectManager.cancelScheduled();
    if (this.socket) {
      this.socket.onclose = null; // Unbind listeners to prevent auto-reconnect
      this.socket.close();
      this.socket = null;
    }
    this.onStatusChangeCallback('disconnected');
  }
}
