import { ReconnectManager } from './ReconnectManager';

export interface RoomLobbyState {
  hostName: string;
  hostElo: number;
  hostReady: boolean;
  challengerName: string | null;
  challengerElo: number | null;
  challengerReady: boolean;
  spectatorsCount: number;
  matchStarted: boolean;
}

export class RoomSocket {
  private socket: WebSocket | null = null;
  private url: string;
  private reconnectManager: ReconnectManager;
  private onMessageCallback: (state: RoomLobbyState) => void;
  private onStatusChangeCallback: (status: 'connected' | 'disconnected' | 'connecting') => void;

  constructor(
    roomId: string,
    onMessage: (state: RoomLobbyState) => void,
    onStatusChange: (status: 'connected' | 'disconnected' | 'connecting') => void
  ) {
    this.url = `ws://${window.location.host}/ws/room/${roomId}`;
    this.onMessageCallback = onMessage;
    this.onStatusChangeCallback = onStatusChange;
    this.reconnectManager = new ReconnectManager();
  }

  /**
   * TECHNICAL: Connects to the room lobby socket endpoint.
   * PLAIN ENGLISH: Connects to the room server to view online players in the lobby.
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

  private registerEvents(): void {
    if (!this.socket) return;

    this.socket.onopen = () => {
      this.reconnectManager.reset();
      this.onStatusChangeCallback('connected');
    };

    this.socket.onmessage = (event) => {
      try {
        const state: RoomLobbyState = JSON.parse(event.data);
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

  private handleDisconnect(): void {
    this.onStatusChangeCallback('disconnected');
    this.reconnectManager.scheduleReconnect(() => this.connect());
  }

  /**
   * TECHNICAL: Sends lobby action trigger to server (e.g. toggle ready state).
   * PLAIN ENGLISH: Tells the room host or player that you are ready to start.
   */
  public sendReadyState(ready: boolean): void {
    if (this.socket && this.socket.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify({ type: 'ready', ready }));
    }
  }

  public disconnect(): void {
    this.reconnectManager.cancelScheduled();
    if (this.socket) {
      this.socket.onclose = null;
      this.socket.close();
      this.socket = null;
    }
    this.onStatusChangeCallback('disconnected');
  }
}
