export interface Data { rows: unknown[]; }
/** v1: fetchData(url) takes the URL as a positional string. */
export function fetchData(url: string): Promise<Data> { return fetch(url).then(r=>r.json()); }
