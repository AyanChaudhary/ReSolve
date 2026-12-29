const { webkit } = require("playwright");
const fs = require("node:fs"),
  http = require("node:http"),
  https = require("node:https"),
  assert = require("node:assert/strict");
const dir = process.argv[2],
  origin = "https://localhost:3313";
const [session, second, third, design] = fs
  .readFileSync(0, "utf8")
  .trim()
  .split(/\s+/);
assert.ok(/^[a-zA-Z0-9_-]{43}$/.test(session));
const server = https.createServer(
  {
    key: fs.readFileSync(dir + "/key.pem"),
    cert: fs.readFileSync(dir + "/cert.pem"),
  },
  (req, res) => {
    const upstream = http.request(
      {
        host: "127.0.0.1",
        port: 3314,
        path: req.url,
        method: req.method,
        headers: req.headers,
      },
      (r) => {
        res.writeHead(r.statusCode, r.headers);
        r.pipe(res);
      },
    );
    upstream.on("error", () => res.end());
    req.pipe(upstream);
  },
);
async function run() {
  await new Promise((resolve) => server.listen(3313, "127.0.0.1", resolve));
  const browser = await webkit.launch();
  try {
    const ctx = await browser.newContext({ ignoreHTTPSErrors: true });
    await ctx.addCookies([
      {
        name: "dsa_session",
        value: session,
        url: origin,
        httpOnly: true,
        secure: true,
        sameSite: "Lax",
      },
    ]);
    const page = await ctx.newPage();
    page.setDefaultTimeout(7000);
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.name));
    page.on("response", (r) => {
      if (r.status() >= 400)
        errors.push(r.status() + " " + new URL(r.url()).pathname);
    });
    const click = (name) =>
      page.getByRole("button", { name, exact: true }).click();
    const accessibility = async () => {
      await page.evaluate(require("axe-core").source);
      const issues = await page.evaluate(async () =>
        (
          await window.axe.run(document, {
            runOnly: {
              type: "tag",
              values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"],
            },
          })
        ).violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
      );
      assert.deepEqual(issues, []);
      console.log("axe passed", new URL(page.url()).pathname.split("/")[1]);
    };
    const fits = async () =>
      assert.ok(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      );
    try {
      await page.goto(origin + "/library/new");
      await page.locator('[name="title"]').fill("Mobile fixture");
      await click("Add to library");
      await page.getByRole("heading", { name: "Mobile fixture" }).waitFor();
      await fits();
      await page.setViewportSize({ width: 375, height: 780 });
      await page.getByRole("link", { name: "approaches", exact: true }).click();
      await page.getByText("Add a solution or notes").click();
      await page.locator('[name="label"]').fill("Reasoning");
      await page.locator('[name="code"]').fill("private example");
      await click("Save approach");
      await page.getByText("Reasoning · original").waitFor();
      await fits();
      const other = await ctx.newPage();
      await other.goto(page.url());
      await other.getByText("Reasoning · original").click();
      await other.locator("[name=code]:visible").fill("Other edit");
      await Promise.all([
        other.waitForEvent("load"),
        other.getByRole("button", { name: "Save approach" }).click(),
      ]);
      await other.getByText("Reasoning · original").waitFor();
      await other.close();
      await page.getByText("Reasoning · original").click();
      await page.locator("[name=code]:visible").fill("Local draft");
      await click("Save approach");
      await page.getByText("Saved · Other edit").waitFor();
      assert.match(errors.shift(), /^412 .*approaches/);
      await page.locator("select:required:visible").selectOption("draft");
      await Promise.all([page.waitForEvent("load"), click("Save approach")]);
      await page.getByText("Reasoning · original").click();
      assert.equal(
        await page.locator("[name=code]:visible").inputValue(),
        "Local draft",
      );
      await page.goto(origin + "/imports/new");
      await page.locator("[type=file]").setInputFiles({
        name: "example.csv",
        mimeType: "text/csv",
        buffer: Buffer.from("external_id,status\n100:A,solved\n"),
      });
      await click("Preview file");
      await page.getByText("Apply valid rows").waitFor();
      await fits();
      await click("Apply valid rows");
      await page.getByRole("heading", { name: "Import results" }).waitFor();
      await page
        .getByRole("heading", { name: "succeeded" })
        .waitFor({ timeout: 15000 });
      await page.getByText("Open record →").waitFor();
      await fits();
      await page.goto(origin + "/settings/connections");
      await page.getByRole("heading", { name: "Connections" }).waitFor();
      await fits();
      await page.goto(origin + "/today");
      await page.getByRole("button", { name: "Generate daily plan" }).waitFor();
      await accessibility();
      await page.getByRole("button", { name: "Generate daily plan" }).focus();
      assert.ok(
        await page.evaluate(() => document.activeElement !== document.body),
      );
      await page.keyboard.press("Enter");
      await page.getByLabel("Daily study time (minutes)").fill("1");
      await click("Regenerate plan");
      await page.getByRole("link", { name: /[1-9] outside plan/ }).click();
      await page.getByText(/unallocated/).waitFor();
      await fits();
      await page
        .getByRole("link", { name: "planner", exact: true })
        .last()
        .click();
      await page.getByLabel("Daily study time (minutes)").fill("30");
      await click("Regenerate plan");
      await page
        .getByRole("button", { name: "Start planned review" })
        .first()
        .click();
      await page.getByText("How did recall go?").waitFor();
      await accessibility();
      assert.ok(
        !(await page.locator("body").innerText()).includes("private example"),
      );
      await fits();
      await page.getByRole("button", { name: /^good/i }).click();
      await page.getByText("Review saved").waitFor();
      await fits();
      await page.goto(origin + "/progress");
      await page
        .getByText(/1 independent successes across 1 due grades/)
        .waitFor();
      await fits();
      await accessibility();
      await page.setViewportSize({ width: 768, height: 980 });
      await page.goto(origin + "/reviews/upcoming");
      await page.getByRole("heading", { name: "Upcoming reviews" }).waitFor();
      await fits();
      const cached = await page.evaluate(async () => {
        await Promise.race([
          navigator.serviceWorker.ready,
          new Promise((_, reject) =>
            setTimeout(() => reject(Error("Service worker timeout")), 6000),
          ),
        ]);
        return (
          await Promise.all(
            (await caches.keys()).map(async (k) =>
              (await (await caches.open(k)).keys()).map(
                (r) => new URL(r.url).pathname,
              ),
            ),
          )
        ).flat();
      });
      assert.deepEqual(cached, ["/offline.html"]);
      await ctx.setOffline(true);
      await page.goto(origin + "/today");
      await page.getByRole("heading", { name: "You’re offline" }).waitFor();
      assert.ok(
        !(await page.locator("body").innerText()).includes("Mobile fixture"),
      );
      await ctx.setOffline(false);
      await page.goto(origin + "/reviews/history");
      await page.getByRole("heading", { name: "Review history" }).waitFor();
      await page
        .getByText(/Next due after review/)
        .first()
        .waitFor();
      console.log("WebKit offline fallback and return to history passed");
      assert.ok(second && third);
      await ctx.addCookies([
        {
          name: "dsa_session",
          value: second,
          url: origin,
          httpOnly: true,
          secure: true,
          sameSite: "Lax",
        },
      ]);
      await require("./mastery-check.cjs")({
        page,
        origin,
        click,
        fits,
        accessibility,
      });
      await ctx.addCookies([
        {
          name: "dsa_session",
          value: third,
          url: origin,
          httpOnly: true,
          secure: true,
          sameSite: "Lax",
        },
      ]);
      for (const mode of ["quick", "deep", "full"]) {
        await page.goto(origin + "/library/new");
        await page.locator("[name=title]").fill("Mode " + mode);
        await click("Add to library");
        await page.getByRole("link", { name: "Review this problem" }).click();
        await click("Start " + mode);
        await page
          .getByText(mode + " recall · open", { exact: true })
          .waitFor();
        await page
          .getByLabel(/Private scratchpad/)
          .fill("Recall the invariant");
        if (mode === "deep") {
          await click("I used a hint");
          await page.getByText("Assisted attempt recorded.").waitFor();
          assert.ok(
            await page.getByRole("button", { name: /^good/i }).isDisabled(),
          );
        }
        await page
          .getByRole("button", { name: mode === "deep" ? /^hard/i : /^good/i })
          .click();
        await page.getByText("Review saved").waitFor();
      }
      await page.goto(origin + "/reviews/history");
      await page
        .getByText(/Next due after review/)
        .first()
        .waitFor();
      assert.equal(await page.getByText(/Next due after review/).count(), 3);
      console.log(
        "Quick, deep and full browser grades, hint restriction and history passed",
      );
      await page.goto(origin + "/mastery/practice");
      await page.getByRole("button", { name: "Test Arrays" }).first().click();
      await page.getByText(/Record an incomplete attempt/).click();
      await page.locator("[name=before]").fill("I only have the prefix total");
      await page.locator("[name=beforeReason]").selectOption("0.5");
      await page.locator("[name=beforeAdapt]").selectOption("0.5");
      await page.locator("[name=beforeNovel]").check();
      await click("Lock attempt and reveal strategy");
      await page.getByText(/independent checkpoint is saved/).waitFor();
      await page.locator("[name=note]").fill("Now compare the two halves");
      for (const key of ["correct", "reason", "adapt"])
        await page.locator("[name=" + key + "]").selectOption("1");
      await click("Finish assessment");
      await page.getByText("Independent solving · 25").waitFor();
      console.log("Assisted completion preserved pre-help evidence");
      await ctx.addCookies([
        {
          name: "dsa_session",
          value: design,
          url: origin,
          httpOnly: true,
          secure: true,
          sameSite: "Lax",
        },
      ]);
      await page.goto(origin + "/settings/preferences");
      await page.getByLabel("Daily study time (minutes)").fill("45");
      await page.getByLabel("Desired recall (%)").fill("85");
      await click("Save changes");
      await page.getByText("Changes saved.").waitFor();
      await page.reload();
      assert.equal(
        await page.getByLabel("Daily study time (minutes)").inputValue(),
        "45",
      );
      assert.equal(
        await page.getByLabel("Desired recall (%)").inputValue(),
        "85",
      );
      await page.getByLabel("Appearance on this device").selectOption("dark");
      await page.setViewportSize({ width: 1440, height: 900 });
      const screens = [
        ["/today", "Today"],
        ["/reviews", "Review queue"],
        ["/reviews/history", "Review history"],
        ["/reviews/upcoming", "Upcoming reviews"],
        ["/plan", "Daily planner"],
        ["/progress", "Learning progress"],
        ["/library", "Problem library"],
        ["/library/new", "Add problem"],
        ["/settings/connections", "Connections"],
        ["/imports", "Import history"],
        ["/imports/new", "Import practice history"],
        ["/mastery", "Overview"],
        ["/mastery/practice", "Practice"],
        ["/mastery/library", "Library skills"],
        ["/mastery/graph", "Skill graph"],
        ["/mastery/journal", "Mistakes"],
        ["/mastery/interview", "Interview"],
        ["/mastery/insights", "Weekly report"],
        ["/mastery/history", "Attempts"],
        ["/mastery/coach", "AI coach"],
        ["/settings/profile", "Your profile"],
        ["/settings/preferences", "Study preferences"],
        ["/settings/privacy", "Privacy"],
        ["/settings/exports", "Export your data"],
        ["/settings/delete", "Delete account"],
      ];
      for (const [path, heading] of screens) {
        await page.goto(origin + path);
        await page
          .getByRole("heading", { name: heading, exact: true })
          .waitFor();
        await page
          .getByRole("navigation", { name: "Study workspace" })
          .waitFor();
        assert.equal(
          await page.locator("html").getAttribute("data-theme"),
          "dark",
        );
        await fits();
        if (
          [
            "/today",
            "/library",
            "/mastery",
            "/settings/preferences",
            "/progress",
          ].includes(path)
        ) {
          await accessibility();
          if (process.env.DSA_DESIGN_SCREENSHOTS)
            await page.screenshot({
              path:
                process.env.DSA_DESIGN_SCREENSHOTS +
                "/" +
                path.slice(1).replaceAll("/", "-") +
                "-desktop.png",
            });
        }
        await page.setViewportSize({ width: 375, height: 780 });
        await fits();
        await page.setViewportSize({ width: 1440, height: 900 });
      }
      console.log(
        "25 workspace screens verified in dark mode at desktop and mobile widths; preferences persisted",
      );
      assert.deepEqual(errors, []);
      console.log(
        "WebKit desktop and mobile authenticated study checks passed",
      );
    } catch (e) {
      console.error(
        errors,
        await page
          .locator("body")
          .innerText()
          .then((t) => t.slice(0, 550)),
      );
      throw e;
    }
  } finally {
    await browser.close();
  }
}
run()
  .catch((e) => {
    console.error(e);
    process.exitCode = 1;
  })
  .finally(() => server.close());
