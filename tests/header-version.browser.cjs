const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium, webkit } = require("playwright");

const root = path.join(__dirname, "../custom_components/vless_gateway");
const { ui_version: uiVersion } = require(path.join(root, "panel_manifest.json"));
const bundle = path.join(root, "frontend/vless-gateway-panel.js");
const panelPath = "/dashboard-vless-gateway?return_to=/dashboard-actions/home";
// Use a deliberately different installed version from the bundle's UI version.
const installedVersion = "1.0.0-beta043";
const displayed = `UI v${uiVersion} / ${installedVersion}`;
const sizes = [[320, 700], [359, 780], [360, 780], [430, 932], [932, 430], [768, 1024], [1024, 768], [1440, 900]];

async function checkBrowser(browserType, executablePath) {
  const browser = await browserType.launch({ headless: true, executablePath });
  try {
    for (const [width, height] of sizes) {
      const context = await browser.newContext({ viewport: { width, height }, hasTouch: true });
      try {
        const page = await context.newPage();
        await page.route("https://ha.test/**", route => route.fulfill({
          contentType: "text/html",
          body: '<!doctype html><style>html,body{height:100%;margin:0}ha-panel{display:block;height:100%;--paper-font-body1_-_font-family:"DejaVu Sans",sans-serif}</style><ha-panel></ha-panel>',
        }));
        await page.goto(`https://ha.test${panelPath}`);
        await page.addScriptTag({ path: bundle });
        await page.evaluate(version => {
          const panel = document.createElement("vless-gateway-panel");
          panel.panel = { config: {
            ui_version: "0.0.1",
            parent_route: "/home/overview",
            integration_version: version,
          } };
          panel.hass = { states: {}, callWS: async () => [] };
          document.querySelector("ha-panel").append(panel);
          sessionStorage.setItem("nikas.specialized.source_route.v1", "/dashboard-actions/home");
          window.titleNavigations = [];
          window.addEventListener("location-changed", () => window.titleNavigations.push(location.pathname));
        }, installedVersion);
        const panel = page.locator("vless-gateway-panel");
        const title = panel.locator("#return-source");
        const versions = title.locator("small");
        await versions.waitFor({ state: "visible" });
        await title.evaluate(element => { window.initialTitle = element; });
        assert.equal(await versions.textContent(), displayed);
        for (const sidebarWidth of width >= 768 && width !== 932 ? [0, 256] : [0]) {
          await page.locator("ha-panel").evaluate((host, sidebar) => { host.style.marginLeft = `${sidebar}px`; }, sidebarWidth);
          const layout = await versions.evaluate(element => {
            const title = element.closest("button").getBoundingClientRect();
            const host = document.querySelector("ha-panel").getBoundingClientRect();
            const range = document.createRange();
            range.selectNodeContents(element);
            const text = range.getBoundingClientRect();
            return { title: title.toJSON(), host: host.toJSON(), text: text.toJSON(),
              lineCount: range.getClientRects().length, fontSize: parseFloat(getComputedStyle(element).fontSize) };
          });
          const { title: plaque, host, text, lineCount, fontSize } = layout;
          assert.equal(plaque.height, 52);
          assert.ok(Math.abs((plaque.left + plaque.right - host.left - host.right) / 2) <= 2);
          assert.equal(lineCount, 1);
          assert.ok(text.left >= plaque.left && text.right <= plaque.right,
            `${browserType.name()} ${width}px: version line exceeds title plaque`);
          assert.ok(fontSize >= 11 && fontSize <= 14);
        }
        const refresh = panel.locator("#refresh");
        assert.equal(await refresh.evaluate(element => getComputedStyle(element).color), "rgb(0, 0, 0)");
        await panel.evaluate(element => {
          element.hass = { ...element.hass, themes: { darkMode: true } };
          element.panel = { config: { ...element.panel.config, integration_version: undefined } };
        });
        await page.waitForFunction(() => document.querySelector("vless-gateway-panel").shadowRoot
          .querySelector("#return-source small").textContent.endsWith(" / —"));
        assert.equal(await refresh.evaluate(element => getComputedStyle(element).color), "rgb(255, 255, 255)");
        assert.equal(await title.evaluate(element => element === window.initialTitle), true);
        await title.focus();
        await page.keyboard.press("Enter");
        await page.evaluate(pathname => history.replaceState(null, "", pathname), panelPath);
        await title.tap();
        assert.deepEqual(await page.evaluate(() => window.titleNavigations), ["/home/overview", "/home/overview"]);
      } finally {
        await context.close();
      }
    }
    console.log(`${browserType.name()}: ${sizes.length} sizes, full versions, theme, persistent title and parent navigation verified`);
  } finally {
    await browser.close();
  }
}

(async () => {
  if (process.env.VLESS_BROWSER !== "webkit") await checkBrowser(chromium, process.env.CHROMIUM_EXECUTABLE);
  if (process.env.VLESS_BROWSER !== "chromium") await checkBrowser(webkit, process.env.WEBKIT_EXECUTABLE);
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
