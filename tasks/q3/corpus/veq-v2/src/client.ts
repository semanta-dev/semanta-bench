export interface Result { rows: unknown[]; }
/** v2 (BREAKING): fetchData({url, signal?}) takes a single options object. */
export function fetchData(opts: { url: string; signal?: AbortSignal }): Promise<Result> { return fetch(opts.url,{signal:opts.signal}).then(r=>r.json()); }
