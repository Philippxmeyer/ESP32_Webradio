// npm install --prefix .build-tests/spotify playwright
// NODE_PATH="$PWD/.build-tests/spotify/node_modules" node tests/test_spotify_ui.cjs
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const root = path.resolve(__dirname, "..");
const out = path.join(root, ".build-tests/spotify/ui");
const source = fs.readFileSync(path.join(root, "WebPage.h"), "utf8");
const html = source.split('R"WEBRADIO(')[1].split(')WEBRADIO"')[0];
const base = {
  stations: [{id:1,name:"Radio",url:"http://example.test/radio.mp3",group:1}],
  groups: [{id:0,name:"Startseite",parent:0},{id:1,name:"Musik",parent:0}],
  hostname:"webradio",activeHostname:"webradio",revision:1,token:"test-token",
  maxStations:48,maxGroups:24,maxBytes:8192,nextId:2,nextGroupId:2
};
(async () => {
  fs.mkdirSync(out, {recursive:true});
  const env = {...process.env};
  if (process.env.CHROMIUM_LIB_DIR) env.LD_LIBRARY_PATH = process.env.CHROMIUM_LIB_DIR;
  const browser = await chromium.launch({headless:true, env});
  try {
    const page = await browser.newPage({viewport:{width:390,height:844}});
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("dialog", dialog => dialog.accept());
    let fixture = structuredClone(base), posts = 0, failSave = false;
    await page.route("http://radio.test/**", async route => {
      const req = route.request(), url = new URL(req.url());
      if (url.pathname === "/") return route.fulfill({contentType:"text/html",body:html});
      if (url.pathname !== "/api/stations") return route.fulfill({status:404,body:""});
      if (req.method() === "GET") return route.fulfill({json:fixture});
      posts++;
      assert.equal(req.headers()["x-radio-token"], fixture.token);
      assert.equal(url.searchParams.get("revision"), String(fixture.revision));
      if (failSave) return route.fulfill({status:500,json:{error:"Simulierter Flashfehler"}});
      const data = req.postDataJSON();
      fixture = {...fixture, ...data, revision:fixture.revision+1,
        stations:data.stations.map(s=>({...s,id:s.id || fixture.nextId++}))};
      return route.fulfill({json:fixture});
    });
    await page.goto("http://radio.test/");
    await page.waitForFunction(()=>!document.querySelector("#workspace").disabled);
    await page.locator(".spotify-help summary").click();
    const open = async () => {
      await page.locator("#spotify-open").click();
      assert(await page.locator("#spotify-editor").isVisible());
    };
    const submit = async value => {
      await page.locator("#spotify-url").fill(value);
      await page.locator("#spotify-form button[type=submit]").click();
    };
    const noOverflow = async () => {
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      assert(await page.locator("dialog[open]").evaluate(e=>e.scrollWidth<=e.clientWidth));
    };
    for (const width of [320,390,768,1440]) {
      await page.setViewportSize({width,height:900});
      await open(); await noOverflow();
      await page.locator("#spotify-editor").screenshot({path:path.join(out, "spotify-"+width+".png")});
      await page.locator("#spotify-cancel").click();
    }
    assert.equal(posts, 0);
    assert(await page.locator("#save").isDisabled());
    await open();
    for (const bad of [
      "https://open.spotify.com/playlist/123",
      "http://localhost:8090/spotify.mp3", "http://127.0.0.2:8090/spotify.mp3",
      "https://192.168.1.50:8090/spotify.mp3",
      "http://user:pass@192.168.1.50:8090/spotify.mp3",
      "http://192.168.1.50:8090/wrong", "http://192.168.1.50:8090/spotify.mp3?token=x",
      "http://192.168.1.50:8090/spotify.mp3#fragment",
      "http://[::1]:8090/spotify.mp3"
    ]) {
      await submit(bad);
      assert(await page.locator("#spotify-editor").isVisible(), bad);
      assert((await page.locator("#spotify-error").textContent()).length > 0, bad);
    }
    await submit("http://192.168.1.50:8090/spotify.mp3");
    assert(await page.locator("#editor").isVisible());
    assert.equal(await page.locator("#name").inputValue(), "Spotify");
    assert.equal(posts, 0);
    await page.locator("#group").selectOption("1");
    await page.locator("#station-form button[type=submit]").click();
    assert.equal(await page.locator("#total").textContent(), "2");
    assert.equal(posts, 0);
    await page.locator("#save").click();
    await page.waitForFunction(()=>document.querySelector("#save").disabled);
    assert.equal(posts, 1);
    assert.equal(fixture.stations[1].url, "http://192.168.1.50:8090/spotify.mp3");
    await page.reload();
    await page.waitForFunction(()=>!document.querySelector("#workspace").disabled);
    await page.locator(".spotify-help summary").click();
    await open(); await submit("http://192.168.1.50:8090/spotify.mp3");
    assert.equal(await page.locator("#editor-title").textContent(), "Sender bearbeiten");
    await page.locator("#cancel-editor").click();
    assert.equal(await page.locator("#total").textContent(), "2");

    // Failed save keeps the prepared Spotify entry for another attempt.
    await open(); await submit("http://192.168.1.51:8090/spotify.mp3");
    await page.locator("#station-form button[type=submit]").click();
    failSave = true;
    await page.locator("#save").click();
    await page.waitForFunction(()=>document.querySelector("#message").textContent.includes("Flashfehler"));
    assert.equal(await page.locator("#total").textContent(), "3");
    assert(await page.locator("#save").isEnabled());

    // The wizard remains usable at capacity to edit a matching bridge URL.
    fixture.stations = Array.from({length:48},(_,i)=>({id:i+1,name:"Radio "+i,
      url:i===0 ? "http://192.168.1.50:8090/spotify.mp3" : "http://example.test/"+i+".mp3",group:1}));
    await page.reload();
    await page.waitForFunction(()=>!document.querySelector("#workspace").disabled);
    await page.locator(".spotify-help summary").click();
    await open(); await submit("http://192.168.1.99:8090/spotify.mp3");
    assert((await page.locator("#spotify-error").textContent()).includes("voll"));
    await submit("http://192.168.1.50:8090/spotify.mp3");
    assert(await page.locator("#editor").isVisible());
    assert.equal(await page.locator("#name").inputValue(), "Radio 0");
    assert.deepEqual(errors, []);
    console.log("Spotify UI passed: 4 widths, invalid URLs, staged save, reload, duplicates, write failure and 48-station limit.");
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error);process.exitCode=1;});
