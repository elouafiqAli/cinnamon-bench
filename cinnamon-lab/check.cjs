// Offline browser smoke tests. Pass --previews to update the gallery.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const { join } = require("node:path");
const preview = process.argv.includes("--previews");
const url = (name) => pathToFileURL(join(__dirname, name + ".html")).href;
const file = url("cinnamon-lab");
async function shot(page, name) {
  if (preview) {
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(__dirname, "assets", "previews", name + ".png") });
  }
}
async function fits(page, label) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  assert.ok(overflow <= 1, label + " overflow " + overflow + "px");
}
async function run() {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
  try {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, offline: true });
    const errors = [];
    ctx.on("page", (p) => p.on("pageerror", (e) => errors.push(e.message)));
    ctx.on("request", (req) => {
      if (/^https?:/.test(req.url())) errors.push(req.url());
    });
    ctx.setDefaultTimeout(4500);
    const page = await ctx.newPage();
    await page.goto(url("index"));
    await page.evaluate(() => Promise.all([...document.images].map((img) => img.decode())));
    await fits(page, "gallery");
    await shot(page, "gallery");
    await page.setViewportSize({ width: 320, height: 810 });
    await fits(page, "narrow gallery");
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.locator('a[href$="#memory-x-ray"]').click();
    await page.locator(".xray:visible").waitFor();
    assert.equal(await page.locator("#view").inputValue(), "memory-x-ray");
    await page.goto(file);
    for (const v of ["home", "chat", "world", "trace", "rules", "desk", "grid", "play"]) {
      const p =
        v === "home"
          ? page
          : await Promise.all([ctx.waitForEvent("page"), page.locator("a.launch." + v).click()]).then(
              (a) => a[0],
            );
      await p.waitForLoadState();
      await p.waitForSelector("body[data-view=" + v + "]");
      await shot(p, v);
      for (const w of [980, 790, 680, 432, 320]) {
        await p.setViewportSize({ width: w, height: 810 });
        await fits(p, v + " at " + w);
        if (w === 432) await shot(p, v + "-n");
      }
      await p.setViewportSize({ width: 1280, height: 900 });
      if (v !== "home") await p.close();
    }
    async function go(hash) {
      await page.goto(file + "#" + hash);
      await page.waitForSelector("body[data-view=" + hash.split("?")[0] + "]");
    }
    const click = (k, v) =>
      page
        .locator('[data-do="' + k + '"]' + (v == null ? "" : '[data-val="' + v + '"]'))
        .first()
        .click();
    await go("chat");
    await click("phone", 1);
    await shot(page, "phone");
    assert.equal(await page.locator(".device").count(), 2);
    await click("phone", 0);
    await page.fill("[data-input=case]", "rolls");
    assert((await page.locator(".case").count()) < 24);
    const [w] = await Promise.all([ctx.waitForEvent("page"), page.locator("a.proof").first().click()]);
    await w.waitForLoadState();
    assert((await w.locator(".split").first().innerText()).includes("19 read · 19 cited"));
    await w.locator(".inspector").evaluate((el) => (el.scrollTop = el.scrollHeight));
    await shot(w, "fork");
    await w.locator("[data-do=stage]").first().click();
    assert.equal(await w.locator(".record.active").count(), 1);
    await w.locator("[data-change=city]").selectOption("Philadelphia");
    assert.equal(await w.locator(".listitem").count(), 33);
    await w.close();
    await go("desk");
    await click("i", 1);
    await click("lock", "world");
    await click("i", 2);
    assert.match(await page.locator("[data-window=world]").innerText(), /Turn 2/);
    assert.match(await page.locator("[data-window=chat]").innerText(), /Turn 3/);
    await click("max", "world");
    await click("max", "world");
    await click("win", "world");
    await page.locator(".dock [data-val=world]").click();
    await go("trace?a=haiku-v2&i=1");
    await click("design");
    await click("design", 3);
    await shot(page, "system");
    await click("recorded");
    await click("step", 2);
    assert.match(await page.locator(".details").innerText(), /repair/);
    await go("rules?a=haiku&b=haiku-v2");
    await click("topic", "tools");
    assert.match(await page.locator(".docs").innerText(), /no_feasible_option/);
    await click("revision", "moved");
    await go("grid");
    await page.selectOption("[data-change=test]", "decision_correct");
    await click("cell", "PHL-L1B,haiku");
    assert.match(await page.locator(".sticky").innerText(), /Philadelphia/);
    await go("play");
    await click("read", "availability");
    await click("guess", "unavailable");
    assert.match(await page.locator(".verdict").innerText(), /matches/);
    await click("next");
    assert.equal(await page.locator(".pick").count(), 7);
    await page.setViewportSize({ width: 1050, height: 742 });
    for (const id of [
      "interactive-paper",
      "memory-x-ray",
      "scenario-dashboard",
      "behavioral-search",
      "what-if-lab",
      "blind-theatre",
    ]) {
      await page.goto(url("cinnamon-directions") + "#" + id);
      await page.waitForFunction((id) => document.getElementById("view").value === id, id);
      assert.equal(await page.locator("[data-variant]:visible").count(), 1);
      await shot(page, id);
      for (const width of [736, 375, 320]) {
        await page.setViewportSize({ width, height: 820 });
        await fits(page, id + " at " + width);
      }
      await page.setViewportSize({ width: 1050, height: 742 });
    }
    const select = (value) => page.selectOption("#view", value);
    await page.getByRole("button", { name: "Choose B" }).click();
    assert.match(await page.locator("#cbverdict").innerText(), /Both turns passed/);
    await select("what-if-lab");
    await page.getByRole("button", { name: "Plan B" }).click();
    assert.match(await page.locator("#cblabanswer").innerText(), /\$24/);
    await select("behavioral-search");
    await page.fill("#cbquery", "step-free");
    assert.match(await page.locator("#cbresult").innerText(), /step-free/);
    await page.locator("[data-cb=page]").last().click();
    assert.match(await page.locator("#cbhits").innerText(), /Result 2/);
    await select("scenario-dashboard");
    await page.locator('[data-cb=family][data-value="5"]').click();
    assert.match(await page.locator("#cbfamily").innerText(), /35 → 32/);
    await select("memory-x-ray");
    await page.locator("#cbscrub").press("Home");
    assert.match(await page.locator("#cbexchange").innerText(), /Marquette/);
    await page.locator('[data-cb=depth][data-value="0"]:visible').click();
    assert.match(await page.locator("#cbfinal").innerText(), /Marquette/);
    await select("interactive-paper");
    await page.locator("[data-cb=paper][data-value=context]").click();
    assert.match(await page.locator("#cbnote").innerText(), /Full exchanges/);
    await page.goto(url("where-the-miss-moved"));
    await shot(page, "moved");
    assert.equal(await page.locator("#cb-miss-case option").count(), 5);
    for (let i = 0; i < 5; i++) {
      await page.selectOption("#cb-miss-case", { index: i });
      for (let j = 0; j < 3; j++) {
        await page.locator("#cb-miss-turns button").nth(j).click();
        assert.equal(await page.locator(".cb-answers>div").count(), 2);
      }
    }
    await page.setViewportSize({ width: 320, height: 780 });
    await fits(page, "misses");
    await page.setViewportSize({ width: 1390, height: 947 });
    await page.goto(url("index"));
    await page.getByText("Compare Mini variants").click();
    assert.equal(await page.locator(".shell").count(), 2);
    await fits(page, "agent atlas");
    await shot(page, "nooa-atlas");
    await page.locator("#primary [data-node=model]").click();
    assert.equal(await page.locator("#secondary [data-node=model]").getAttribute("aria-pressed"), "true");
    assert.ok(await page.locator(".promptText mark").count() > 0);
    await page.locator("#close").click();
    await page.locator("#compare").click();
    await page.locator("#candidateView").selectOption("Prompts");
    await page.locator("#chooser [type=submit]").click();
    assert.equal(await page.locator("#secondary .reader").getAttribute("data-section"), "system");
    await page.locator("#primary [data-topic=repair]").click();
    assert.match(await page.locator("#primary .promptText").textContent(), /decide alone/);
    assert.doesNotMatch(await page.locator("#secondary .promptText").textContent(), /decide alone/);
    assert.deepEqual(errors, []);
    console.log("Checked the workspace, six directions, five paired examples and the NOOA atlas offline.");
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
