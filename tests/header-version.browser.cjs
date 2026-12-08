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
const panelPage = '<!doctype html><style>html,body{height:100%;margin:0}ha-panel{display:block;height:100%;--paper-font-body1_-_font-family:"DejaVu Sans",sans-serif}</style><ha-panel></ha-panel>';

async function checkRefresh(browser) {
  const context = await browser.newContext({ viewport: { width: 320, height: 700 }, hasTouch: true });
  try {
    const page = await context.newPage();
    const start = Date.UTC(2026, 0, 1);
    await page.clock.install({ time: new Date(start) });
    await page.route("https://ha.test/**", route => route.fulfill({ contentType: "text/html", body: panelPage }));
    await page.goto(`https://ha.test${panelPath}`);
    await page.addScriptTag({ path: bundle });
    await page.evaluate(() => {
      const panel = document.createElement("vless-gateway-panel");
      window.testPanel = panel;
      window.refreshCalls = [];
      window.refreshReply = () => Promise.resolve({ success: true });
      panel.panel = { config: { integration_version: "1.0.0-beta043" } };
      panel.hass = {
        states: {},
        callWS(message) {
          if (message.type === "config/entity_registry/list") return Promise.resolve([]);
          window.refreshCalls.push(message);
          return window.refreshReply();
        },
      };
      document.querySelector("ha-panel").append(panel);
    });
    const panel = page.locator("vless-gateway-panel");
    const refresh = panel.locator("#refresh");
    const status = panel.locator("#refresh-status");
    const overview = panel.locator(".hero-state");
    const viewport = panel.locator(".nikas-shell__viewport");
    await refresh.waitFor();
    assert.match(await overview.textContent(), /Нет данных/);
    const scrollBefore = await viewport.evaluate(element => {
      element.scrollTop = 73;
      return element.scrollTop;
    });
    assert.ok(scrollBefore > 0);
    const title = await panel.locator("#return-source").boundingBox();
    const buttonLayout = () => refresh.evaluate(button =>
      [button.offsetLeft, button.offsetTop, button.offsetWidth, button.offsetHeight]);
    const originalButton = await buttonLayout();
    assert.deepEqual(originalButton.slice(2), [44, 44]);
    await refresh.evaluate(button => { window.originalRefreshButton = button; });
    await page.clock.pauseAt(new Date(start + 60_000));

    const readFeedback = () => refresh.evaluate(button => {
      const icon = button.querySelector("ha-icon");
      const style = getComputedStyle(icon);
      return {
        state: button.dataset.refreshState,
        label: button.getAttribute("aria-label"),
        busy: button.getAttribute("aria-busy"),
        disabled: button.disabled,
        icon: icon.getAttribute("icon"),
        color: style.color,
        animation: style.animationName,
        duration: style.animationDuration,
        outline: getComputedStyle(button).outlineStyle,
        sameButton: button === window.originalRefreshButton,
      };
    });
    const state = async () => (await readFeedback()).state;
    const calls = () => page.evaluate(() => window.refreshCalls);
    const waitForReply = () => page.evaluate(() => {
      window.refreshReply = () => new Promise((resolve, reject) => {
        window.settleRefresh = { resolve, reject };
      });
    });

    await refresh.tap({ force: true });
    assert.deepEqual(await calls(), [{ type: "vless_gateway/refresh" }]);
    assert.deepEqual(await readFeedback(), {
      state: "busy", label: "Обновление данных", busy: "true", disabled: true,
      icon: "mdi:refresh", color: "rgb(0, 0, 0)", animation: "vless-spin",
      duration: "0.9s", outline: "none", sameButton: true,
    });
    await page.clock.runFor(899);
    assert.equal(await state(), "busy");
    await page.clock.runFor(1);
    const success = await readFeedback();
    assert.equal(success.state, "success");
    assert.equal(success.icon, "mdi:check");
    assert.equal(success.color, "rgb(67, 160, 71)");
    assert.equal(success.label, "Запрос обновления выполнен");
    assert.equal(success.busy, "false");
    assert.equal(success.disabled, false);
    assert.equal(await status.textContent(), success.label);
    assert.match(await overview.textContent(), /Нет данных/);
    assert.equal(await viewport.evaluate(element => element.scrollTop), scrollBefore);
    assert.deepEqual(await buttonLayout(), originalButton);
    assert.deepEqual(await panel.locator("#return-source").boundingBox(), title);
    await page.clock.runFor(1399);
    assert.equal(await state(), "success");
    await page.clock.runFor(1);
    assert.equal(await state(), "idle");

    await waitForReply();
    await refresh.focus();
    await page.keyboard.press("Enter");
    await page.evaluate(() => {
      const panel = window.testPanel;
      panel._refresh();
      panel.shadowRoot.querySelector("#refresh").dispatchEvent(new MouseEvent("click", { bubbles: true }));
      panel.shadowRoot.querySelector('[data-view="routes"]').click();
      panel.hass = { ...panel.hass, themes: { darkMode: true } };
      panel.panel = { config: {
        ...panel.panel.config,
        preferred_view: "overview",
        entity_roles: { gateway_status: "sensor.bound_gateway" },
      } };
    });
    assert.equal((await calls()).length, 2);
    await page.clock.runFor(1600);
    assert.equal(await state(), "busy");
    assert.equal((await readFeedback()).color, "rgb(255, 255, 255)");
    assert.equal(await panel.locator('[data-view="routes"]').getAttribute("aria-current"), "page");
    assert.equal((await readFeedback()).sameButton, true);
    await page.evaluate(() => window.settleRefresh.resolve({ success: false }));
    const failure = await readFeedback();
    assert.equal(failure.state, "error");
    assert.equal(failure.icon, "mdi:alert-circle-outline");
    assert.equal(failure.color, "rgb(229, 57, 53)");
    assert.equal(failure.disabled, false);
    assert.equal(await status.textContent(), "Не удалось обновить данные");
    assert.ok(await status.evaluate(element => element.getBoundingClientRect().width > 1));

    await page.clock.runFor(300);
    await page.emulateMedia({ reducedMotion: "reduce" });
    await refresh.click({ force: true });
    const reduced = await readFeedback();
    assert.equal(reduced.animation, "none");
    assert.equal(reduced.outline, "solid");
    assert.equal(reduced.busy, "true");
    await page.clock.runFor(1400);
    assert.equal(await state(), "busy");
    await page.evaluate(() => window.settleRefresh.reject(new Error("internal request detail")));
    assert.equal(await state(), "error");
    assert.equal(await status.textContent(), "Не удалось обновить данные");
    await page.clock.runFor(1400);
    assert.equal(await state(), "idle");

    await refresh.click({ force: true });
    await page.evaluate(() => {
      window.testPanel.remove();
      window.settleRefresh.resolve({ success: true });
      document.querySelector("ha-panel").append(window.testPanel);
    });
    await page.clock.runFor(2400);
    assert.equal(await state(), "idle");
    assert.equal((await readFeedback()).sameButton, true);
    await page.evaluate(() => {
      window.testPanel.hass = { ...window.testPanel.hass, callWS: undefined };
    });
    await refresh.click({ force: true });
    await page.clock.runFor(900);
    assert.equal(await state(), "error");
    await page.clock.runFor(1400);
    assert.equal(await state(), "idle");
    assert.equal((await calls()).length, 4);
  } finally {
    await context.close();
  }
}

async function checkBrowser(browserType, executablePath) {
  const browser = await browserType.launch({ headless: true, executablePath });
  try {
    for (const [width, height] of sizes) {
      const context = await browser.newContext({ viewport: { width, height }, hasTouch: true });
      try {
        const page = await context.newPage();
        await page.route("https://ha.test/**", route => route.fulfill({
          contentType: "text/html",
          body: panelPage,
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
    await checkRefresh(browser);
    console.log(`${browserType.name()}: read-only refresh, timing, recovery, offline state and persistent Header verified`);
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
