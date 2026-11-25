/** Only the latest request may publish; cleanup invalidates even without a replacement. */
export function createRequestGate(scope: () => unknown = () => null) {
  let generation = 0;
  return {
    start() {
      const current = ++generation;
      const identity = scope();
      return () => current === generation && identity === scope();
    },
    cancel() { generation++; },
  };
}
