const assert = require("node:assert/strict");
const { test } = require("node:test");
const { backendEnv } = require("../src/backend-env.js");

test("desktop cannot inherit model credentials or routing from the launching shell", () => {
  const env = backendEnv({
    PATH: "/usr/bin", OPENROUTER_API_KEY: "shell-secret", openrouter_api_key: "lowercase-secret",
    TYPESAFE_API_KEY: "old-key", KAIROS_BASE_URL: "https://old.invalid",
    CTB_MODEL_PROVIDER: "kairos", CTB_ENV_FILE: "/wrong/.env", BYBIT_DEMO_API_KEY: "wrong-account",
    PYTHONPATH: "/untrusted",
  }, { home: "/private/app-data", port: 18800, ui: "/bundled/ui" });
  assert.equal(env.PATH, "/usr/bin");
  assert.equal(env.CTB_HOME, "/private/app-data");
  assert.equal(env.CTB_PORT, "18800");
  assert.equal(env.CTB_UI_DIR, "/bundled/ui");
  assert.equal(env.CTB_SUPERVISED, "1");
  assert.equal(env.CTB_HOST, "127.0.0.1");
  assert.equal(env.OPENROUTER_API_KEY, undefined);
  assert.equal(env.openrouter_api_key, undefined);
  assert.equal(env.CTB_ENV_FILE, undefined);
  assert.equal(env.TYPESAFE_API_KEY, undefined);
  assert.equal(env.KAIROS_BASE_URL, undefined);
  assert.equal(env.BYBIT_DEMO_API_KEY, undefined);
  assert.equal(env.PYTHONPATH, undefined);
});
