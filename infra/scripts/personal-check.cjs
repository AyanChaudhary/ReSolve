// Smoke test only the dedicated local identity. No learner records are changed.
const { webkit } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
(async () => {
  const browser = await webkit.launch();
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(9000);
    await page.goto("http://localhost:3000/sign-in");
    const key = page.getByLabel("Personal workspace key");
    await key.fill("invalid");
    await page.getByRole("button", { name: "Open private workspace" }).click();
    await page.getByText(/Could not unlock/).waitFor();
    await key.fill(fs.readFileSync(".env.personal-key", "utf8").trim());
    await page.getByRole("button", { name: "Open private workspace" }).click();
    await page.getByRole("heading", { name: "Today", exact: true }).waitFor();
    await page.goto("http://localhost:3000/settings/profile");
    await page
      .getByText("private@local-demo.invalid", { exact: true })
      .waitFor();
    await page.goto("http://localhost:3000/mastery");
    await page.getByRole("heading", { name: "Overview" }).waitFor();
    await page.getByRole("button", { name: "Sign out" }).click();
    await key.waitFor();
    assert.ok(
      !(await page.context().cookies()).some((c) => c.name === "dsa_session"),
    );
    console.log(
      "Private localhost unlock, identity, mastery and logout passed",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e.name, e.message.split("\n")[0]);
  process.exitCode = 1;
});
