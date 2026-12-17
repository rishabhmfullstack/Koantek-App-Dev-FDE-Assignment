import { test, expect } from "@playwright/test";
test("profile and expertise persist after reload", async ({ page }) => {
  await page.goto("/profile");
  await page.getByLabel("Full name", { exact: true }).fill("Asha Rao");
  await page
    .getByLabel("Professional summary")
    .fill("Sharing reliable data architecture patterns.");
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("Profile saved", { exact: true })).toBeVisible();
  const skill = page.getByLabel("FastAPI", { exact: true });
  if (!(await skill.isChecked())) await skill.check();
  await page.getByLabel("Proficiency for FastAPI").selectOption("Advanced");
  await page.getByRole("button", { name: "Save expertise" }).click();
  await expect(
    page.getByText("Expertise saved", { exact: true }),
  ).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Professional summary")).toHaveValue(
    "Sharing reliable data architecture patterns.",
  );
  await expect(page.getByLabel("FastAPI", { exact: true })).toBeChecked();
});
test("register a real project with technologies", async ({ page }) => {
  await page.goto("/projects");
  await page.getByRole("button", { name: "Register project" }).click();
  await page
    .getByLabel("Project name")
    .fill("E2E knowledge platform " + Date.now());
  await page.getByLabel("Industry / domain").fill("Finance");
  await page
    .getByLabel("Project description")
    .fill("Fictional engagement for shared learning.");
  await page.getByLabel("Python", { exact: true }).check();
  await page.getByRole("button", { name: "Save project" }).click();
  await expect(page.getByText("Project saved", { exact: true })).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("heading", { name: /E2E knowledge platform/ }).first(),
  ).toBeVisible();
});
test("backend discovery filtering and consultant details", async ({ page }) => {
  await page.goto("/consultants");
  await page.getByLabel("Skill", { exact: true }).fill("Python");
  await page
    .getByRole("combobox", { name: "Proficiency", exact: true })
    .selectOption("Expert");
  await page
    .getByRole("combobox", { name: "Availability", exact: true })
    .selectOption("true");
  await expect(
    page.getByRole("link", { name: "Ben Carter", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Diego Silva", exact: true }),
  ).not.toBeVisible();
  await page.getByRole("link", { name: "Ben Carter", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Ben Carter", exact: true }),
  ).toBeVisible();
});
test("matching is ordered explained and excludes current consultant", async ({
  page,
}) => {
  await page.goto("/matchmaker");
  await page.getByLabel("Python", { exact: true }).check();
  await page.getByLabel("FastAPI", { exact: true }).check();
  await page.getByRole("button", { name: "Find matches" }).click();
  await expect(
    page.getByText(/required skills; proficiency/).first(),
  ).toBeVisible();
  const cards = page.locator("article");
  await expect(cards).toHaveCount(5);
  await expect(cards.getByText("Asha Rao", { exact: true })).toHaveCount(0);
  const scores = await cards
    .locator("span")
    .filter({ hasText: /% match/ })
    .allTextContents();
  const values = scores.map((s) => parseFloat(s));
  expect(values).toEqual([...values].sort((a, b) => b - a));
});
test("two consultants complete a knowledge-sharing lifecycle", async ({
  page,
}) => {
  await page.goto("/consultants");
  await page.getByLabel("Name", { exact: true }).fill("Ben");
  await page.getByRole("link", { name: "Ben Carter", exact: true }).click();
  const title = "E2E sharing " + Date.now();
  await page.getByLabel("Request title").fill(title);
  await page
    .getByLabel("Description", { exact: true })
    .fill("Please share your API architecture review patterns.");
  await page.getByRole("button", { name: "Send request" }).click();
  await expect(page.getByRole("heading", { name: title })).toBeVisible();
  const detail = page.url();
  await page.goto("/requests");
  await page.getByRole("button", { name: "Outgoing", exact: true }).click();
  await expect(page.getByText(title, { exact: true })).toBeVisible();
  await page.getByLabel("Demo account").selectOption("ben@demo.koantek.com");
  await page.waitForURL("/");
  await expect(page.getByLabel("Demo account")).toHaveValue(
    "ben@demo.koantek.com",
  );
  await page.goto("/requests");
  await page.getByText(title, { exact: true }).click();
  await page.getByRole("button", { name: "Accept request" }).click();
  await page.getByRole("button", { name: "Confirm", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Complete request" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Complete request" }).click();
  await page.getByRole("button", { name: "Confirm", exact: true }).click();
  await expect(
    page.getByText("Completed", { exact: true }).first(),
  ).toBeVisible();
  await page.getByLabel("Demo account").selectOption("asha@demo.koantek.com");
  await page.waitForURL("/");
  await expect(page.getByLabel("Demo account")).toHaveValue(
    "asha@demo.koantek.com",
  );
  await page.goto(detail);
  await expect(
    page.getByText("Completed", { exact: true }).first(),
  ).toBeVisible();
});
test("invalid input and unauthorized API actions fail safely", async ({
  page,
  request,
}) => {
  await page.goto("/profile");
  await page.getByLabel("Full name", { exact: true }).fill("A");
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  const me = await (await request.get("/api/v1/me")).json();
  const { id, skills, projects, ...profile } = me;
  void skills;
  void projects;
  expect(
    (
      await request.patch("/api/v1/consultants/" + id, {
        headers: { "X-Dev-User": "ben@demo.koantek.com" },
        data: profile,
      })
    ).status(),
  ).toBe(403);
  expect(
    (
      await request.post("/api/v1/requests", {
        data: {
          recipient_id: id,
          title: "Self request",
          description: "Cannot request myself",
          request_type: "Knowledge Sharing",
        },
      })
    ).status(),
  ).toBe(422);
});
test("production assets API and nested refresh work", async ({
  page,
  request,
}) => {
  await page.goto("/consultants");
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Consultant directory" }),
  ).toBeVisible();
  expect((await request.get("/api/v1/me")).status()).toBe(200);
  expect((await request.get("/api/v1/missing")).status()).toBe(404);
  await page.screenshot({ path: "../artifacts/directory.png", fullPage: true });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "People you could learn from" }),
  ).toBeVisible();
  await page.screenshot({ path: "../artifacts/dashboard.png", fullPage: true });
});
