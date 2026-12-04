import { expect, test } from "@playwright/test";

test("login page renders light theme and demo login works", async ({ page }) => {
  await page.goto("/login");
  await expect(page.getByText("Regional Health Database")).toBeVisible();

  // Verify light theme background
  const bgColor = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  expect(bgColor).toBe("rgb(247, 250, 252)"); // #F7FAFC

  // Fill demo credentials via quick button
  await page.getByRole("button", { name: "doctor", exact: true }).click();
  await page.getByRole("button", { name: "Sign In" }).click();

  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.getByText("Regional Healthcare Overview")).toBeVisible();
});

test("patient registration generates RHD-PAT-XXXXXX and displays profile", async ({ page }) => {
  await page.goto("/login");
  await page.getByRole("button", { name: "receptionist", exact: true }).click();
  await page.getByRole("button", { name: "Sign In" }).click();
  await expect(page).toHaveURL(/\/dashboard/);

  await page.goto("/patients");
  await page.getByRole("button", { name: "Register Patient" }).click();
  const uniqueSuffix = Date.now().toString().slice(-5);
  await page.locator("form input").nth(0).fill(`Test${uniqueSuffix}`);
  await page.locator("form input").nth(1).fill("Cameroon");
  await page.locator('form input[type="date"]').fill("1992-03-15");
  await page.getByRole("button", { name: /Generate Regional ID/i }).click();

  await expect(page.getByText(/RHD-PAT-/)).toBeVisible();
});
