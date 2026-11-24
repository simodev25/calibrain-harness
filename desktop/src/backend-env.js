"use strict";

// App-local .env is the only source of credentials and model settings.
function backendEnv(source, { home, port, ui }) {
  const env = Object.fromEntries(Object.entries(source).filter(
    ([key]) => !/^(CTB_|BYBIT_|OPENROUTER_|KAIROS_|TYPESAFE_|PYTHON)/i.test(key)
  ));
  return {
    ...env, CTB_HOME: home, CTB_HOST: "127.0.0.1", CTB_PORT: String(port), CTB_UI_DIR: ui,
    CTB_SUPERVISED: "1", PYTHONUNBUFFERED: "1", PYTHONIOENCODING: "utf-8", PYTHONDONTWRITEBYTECODE: "1",
  };
}

module.exports = { backendEnv };
