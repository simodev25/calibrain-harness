import assert from 'node:assert/strict';
import test from 'node:test';

test('Research Lab follows the backend in Next dev and stays same-origin in the static export', async () => {
  const saved = process.env.NODE_ENV;
  try {
    process.env.NODE_ENV = 'development';
    const dev = await import('../lib/api.ts?lab-development');
    assert.equal(dev.RESEARCH_LAB_HREF, 'http://127.0.0.1:8800/research-lab');
    process.env.NODE_ENV = 'production';
    const prod = await import('../lib/api.ts?lab-production');
    assert.equal(prod.RESEARCH_LAB_HREF, '/research-lab');
  } finally {
    if (saved === undefined) delete process.env.NODE_ENV;
    else process.env.NODE_ENV = saved;
  }
});
