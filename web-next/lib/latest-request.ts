/** Only the latest request may publish; cleanup invalidates even without a replacement. */
export function createRequestGate() {
  let generation = 0;
  return {
    start() {
      const current = ++generation;
      return () => current === generation;
    },
    cancel() { generation++; },
  };
}
