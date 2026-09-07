// End-to-end test covering the registration -> login -> dashboard flow
// against a running frontend + backend (see the config file's header for
// how to run this).
//
// Typechecks cleanly against the real frontend markup (verified: selectors
// like getByLabel("Full name") and role="alert" match
// frontend/src/pages/{LoginPage,RegisterPage,DashboardPage}.tsx exactly),
// but has NOT been run against a live browser -- see
// docs/TROUBLESHOOTING.md for why. Treat first-run failures as "verify
// against reality," not as proof the app is broken.
import { test, expect } from "@playwright/test";

function uniqueEmail(): string {
  return `e2e-${Date.now()}@example.com`;
}

test.describe("Student registration and login", () => {
  test("a new student can register, then log in, and reach the dashboard", async ({ page }) => {
    const email = uniqueEmail();

    await page.goto("/register");
    await page.getByLabel("Full name").fill("E2E Test Student");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password", { exact: true }).fill("SecurePass123");
    await page.getByLabel("Confirm password").fill("SecurePass123");
    await page.getByRole("button", { name: "Create account" }).click();

    await expect(page).toHaveURL(/\/login/);

    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill("SecurePass123");
    await page.getByRole("button", { name: "Sign in" }).click();

    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.getByText(/Welcome/)).toBeVisible();
  });

  test("logging in with the wrong password shows an error", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Email").fill("nonexistent@example.com");
    await page.getByLabel("Password").fill("WrongPassword");
    await page.getByRole("button", { name: "Sign in" }).click();

    await expect(page.getByRole("alert")).toContainText("Incorrect email or password");
  });
});
