import type { SessionInfo } from "./types";

const BACKEND_PORT = 8000;

export function getBackendHttpUrl(): string {
  return `http://${window.location.hostname}:${BACKEND_PORT}`;
}

export function getBackendWsUrl(roomCode: string, playerId: string, token: string): string {
  return `ws://${window.location.hostname}:${BACKEND_PORT}/ws/${roomCode}/${playerId}?token=${token}`;
}

export async function fetchLanIp(): Promise<string> {
  const res = await fetch(`${getBackendHttpUrl()}/api/lan-info`);
  if (!res.ok) return window.location.hostname;
  const data = (await res.json()) as { local_ip: string };
  return data.local_ip;
}

export async function createRoom(name: string): Promise<SessionInfo> {
  const res = await fetch(`${getBackendHttpUrl()}/api/rooms`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  if (!res.ok) {
    const err = (await res.json()) as { detail?: string };
    throw new Error(err.detail ?? "Failed to create room");
  }
  return (await res.json()) as SessionInfo;
}

export async function joinRoom(code: string, name: string): Promise<SessionInfo> {
  const res = await fetch(`${getBackendHttpUrl()}/api/rooms/${code.trim().toUpperCase()}/join`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  if (!res.ok) {
    const err = (await res.json()) as { detail?: string };
    throw new Error(err.detail ?? "Failed to join room");
  }
  return (await res.json()) as SessionInfo;
}