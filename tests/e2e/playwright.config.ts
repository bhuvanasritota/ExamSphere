// Playwright config for end-to-end tests against a running instance of the
// full stack (frontend + backend, e.g. via `docker compose up`).
//
// STATUS: the test files typecheck cleanly (`npx tsc -b` passes with
// @playwright/test + @types/node installed) but have NOT been executed
// against a real browser -- Playwright needs to download browser binaries,
// which requires network access this sandbox didn't have (see
// docs/TROUBLESHOOTING.md). Install and run it yourself once you have the
// stack running:
//
//   cd tests/e2e
//   npm install
//   npx playwright install --with-deps chromium
//   npx playwright test
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: ".",
  fullyParallel: true,
  retries: 0,
  reporter: "html",
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:5173",
    trace: "on-first-retry",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
