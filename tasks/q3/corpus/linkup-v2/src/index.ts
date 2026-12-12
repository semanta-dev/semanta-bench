export interface Conn { id: string; }
/** v2 (BREAKING): connect(url, apiKey) — apiKey is now a REQUIRED second argument. */
export function connect(url: string, apiKey: string): Conn { void url; void apiKey; return { id: "c" }; }
