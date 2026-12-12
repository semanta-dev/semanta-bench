export interface Root { render(element: unknown): void; }
/** v18: createRoot(container) returns a Root; call root.render(element). */
export function createRoot(container: unknown): Root { void container; return { render() {} }; }
