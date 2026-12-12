export interface Conn { id: string; }
/** v1: connect(url) — single positional URL argument. */
export function connect(url: string): Conn { void url; return { id: "c" }; }
