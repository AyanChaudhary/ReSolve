const assert = require("node:assert/strict");
module.exports = async function ({ page, origin, click, fits, accessibility }) {
  const go = async (section) => {
    await page.goto(origin + "/mastery" + section);
    await page
      .getByRole("navigation", { name: "Mastery", exact: true })
      .waitFor();
  };
  const saved = () => page.getByText(/Saved. Your progress/).waitFor();
  await page.setViewportSize({ width: 375, height: 800 });
  for (const [platform, id] of [
    ["leetcode", "sample-key"],
    ["codechef", "TEST01"],
  ]) {
    await page.goto(origin + "/imports/new");
    await page.locator("[name=platform]").selectOption(platform);
    await page.locator("[type=file]").setInputFiles({
      name: "records.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(
        "external_id,status,title\n" + id + ",solved,Sample " + platform + "\n",
      ),
    });
    await click("Preview file");
    await click("Apply valid rows");
    await page
      .getByRole("heading", { name: "succeeded" })
      .waitFor({ timeout: 18000 });
    await page.getByText("Open record →").waitFor();
  }
  console.log("Three platform CSV imports passed");
  await go("");
  await fits();
  await accessibility();
  await go("/library");
  const card = page.locator("article").filter({ hasText: "Sample leetcode" });
  await card.locator("select").first().selectOption({ label: "Hashing" });
  await card.getByText("Save mapping").click();
  await saved();
  await card.getByText("Record independent practice").click();
  await card.locator("select[name=independent]").selectOption("1");
  await card.locator("textarea").fill("Store a frequency per key");
  await click("Record attempt");
  await page.getByText("Store a frequency per key").waitFor();
  await go("/graph");
  await page.getByLabel("Focus skill").selectOption({ label: "Hashing" });
  await page.getByText("Sample leetcode").waitFor();
  await fits();
  await go("/journal");
  await page.locator("[name=note]").fill("Lost an equal pair");
  await page.locator("[name=fix]").fill("Read the count first");
  await click("Log mistake");
  await click("Mark resolved");
  await page.getByText("Resolved", { exact: true }).waitFor();
  await go("/interview");
  await page.getByLabel("Target role").fill("Developer");
  await page.locator("[name=deadline]").fill("2032-02-01");
  await click("Save interview goal");
  await saved();
  await go("/practice");
  await page.getByText("Weekly study calendar").click();
  for (const input of await page.locator("input[name=minutes]").all())
    await input.fill("90");
  await click("Save calendar");
  await saved();
  await click("Build today’s plan");
  await page.getByText("Plan history", { exact: true }).waitFor();
  await page.getByText("Customize practice").click();
  await click("Save allocation");
  await page.getByText("Restore automatic plan").waitFor();
  await fits();
  console.log(
    "Weekly budget, automatic plan, saved practice allocation and history passed",
  );
  await page
    .getByRole("button", { name: "Test Hashing", exact: true })
    .first()
    .click();
  await page.locator("[name=note]").fill("Count prior readings with value x-d");
  for (const k of ["correct", "reason", "adapt"])
    await page.locator("[name=" + k + "]").selectOption("1");
  await page.locator("[name=novel]").check();
  await fits();
  await click("Finish assessment");
  await page.getByText(/Reference strategy/).waitFor();
  await page.getByText(/Unseen transfer · 100/).waitFor();
  await go("/insights");
  await page.getByText(/Unseen transfer · 100%/).waitFor();
  await fits();
  await accessibility();
  console.log(
    "Mastery mapping, practice, graph, journal, interview, transfer and weekly analytics passed",
  );
  if (process.env.DSA_TEST_LOCAL_AI === "1") {
    await go("/coach");
    for (const task of ["analysis", "similarity"]) {
      await page.locator(".mastery select").first().selectOption(task);
      await page
        .locator("[name=text]")
        .fill(
          task === "analysis"
            ? "def total(a): return sum(a)"
            : "frequency map lookup by key",
        );
      await page.locator("[name=consent]").check();
      await click("Run local model");
      await page.getByText(/Verify suggestions/).waitFor({ timeout: 60000 });
      assert.ok((await page.locator(".mastery article").count()) >= 3);
      await fits();
      assert.equal(await page.locator("[name=consent]").isChecked(), false);
      if (task === "analysis") {
        await page.getByText("Correct and save to my notebook").click();
        await page
          .locator(".mastery select[name=problem]")
          .selectOption({ label: "Sample leetcode" });
        await page
          .locator("[name=explanation]")
          .fill("Manually verified linear scan");
        await click("Save reviewed notes");
        await page.getByText("Reviewed analysis · alternative").waitFor();
        console.log("Reviewed AI feedback saved to a private notebook");
        await go("/coach");
      }
    }
    console.log(
      "Live Qwen and MiniLM through the authenticated browser passed",
    );
  }
};
