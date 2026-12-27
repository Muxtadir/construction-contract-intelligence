import { chromium } from "playwright";
import assert from "node:assert/strict";
const url = process.env.TEST_URL || "http://127.0.0.1:18741";
const hosted = url.startsWith("https:");
const browser = await chromium.launch({ channel: "chrome" });
try {
  const p = await browser.newPage({ viewport: { width: 1440, height: 940 } });
  p.setDefaultTimeout(12000);
  p.on("pageerror", console.error);
  const snap = async (name) => {
    if (process.env.SHOTS)
      await p.screenshot({
        path: process.env.SHOTS + "/" + name + ".png",
        fullPage: true,
      });
  };
  const click = (name) =>
    p.getByRole("button", { name, exact: true }).first().click();
  const ready = () => p.locator("fieldset:not([disabled])").waitFor();
  const start = Date.now();
  await p.goto(url, { timeout: 120000 });
  await click("Explore Live Demo");
  await ready();
  console.log("Dashboard ms", Date.now() - start);
  await snap("01-dashboard");
  await click("Public explorer");
  await p.getByLabel("Filter").fill("concrete");
  await snap("02-catalog");
  await click("Projects");
  await p.getByLabel("Project name").fill("Bridge annex · Fictional");
  await click("Create project");
  await ready();
  await click("Documents");
  if (!hosted) {
    for (const [name, psi] of [
      ["Plans", 4800],
      ["Notes", 5100],
    ]) {
      await p.locator("input[type=file]").setInputFiles({
        name: name + ".txt",
        mimeType: "text/plain",
        buffer: Buffer.from(
          "Bridge columns concrete strength " + psi + " psi at 28 days.",
        ),
      });
      await snap("03-upload");
      await click("Upload and index");
      await p.getByRole("heading", { name: name + ".txt" }).waitFor();
    }
  } else {
    await click("Projects");
    await click("Bayview Medical Center Expansion");
    await ready();
  }
  await click("AI search");
  await p.getByLabel("Ask about").fill("concrete strength columns");
  await click("Search");
  await p.getByText("Closest source excerpt").waitFor();
  await snap("04-search");
  await click("Inspect source");
  await p.getByRole("dialog").waitFor();
  await snap("05-citation");
  await click("Close");
  await click("Compare");
  await snap("06-comparison");
  if (process.env.MODEL_TEST) {
    const response = p.waitForResponse(
      (r) => r.url().endsWith("/rfis") && r.request().method() === "POST",
      { timeout: 55000 },
    );
    await click("Draft with model");
    const draft = await (await response).json();
    console.log(JSON.stringify(draft.generation));
    assert.equal(draft.generation.mode, process.env.MODEL_TEST);
    if (draft.generation.mode === "live") {
      assert(draft.generation.output_tokens > 0);
      assert.equal(draft.finding.citations.length, 2);
      draft.finding.citations.forEach((c, i) => {
        for (const k of ["document_id", "revision", "page_or_section"])
          assert.equal(c[k], draft.evidence[i][k]);
        assert.equal(c.quote, draft.evidence[i].excerpt);
      });
      assert.equal(draft.question, draft.finding.clarification);
      await p.getByText("Live model selection").waitFor();
      console.log(draft.question);
      await snap("model");
    }
  } else await click("Draft RFI");
  await p.getByLabel("Subject").fill("Confirm concrete strength for columns");
  await click("Save draft");
  await ready();
  await snap("07-draft");
  await click("Submit for review");
  await click("Approve");
  await ready();
  await p.getByText(/Approved · Version/).waitFor();
  await snap("08-approval");
  const downloaded = p.waitForEvent("download");
  await click("Export saved PDF");
  const file = await downloaded;
  assert.equal(await file.failure(), null);
  if (process.env.SHOTS) await file.saveAs(process.env.SHOTS + "/export.pdf");
  await click("Audit history");
  await snap("09-audit");
  await click("Evaluation");
  await snap("10-evaluation");
  await click("Settings");
  await p.reload();
  await ready();
  await click("RFIs");
  await p.getByText(/columns \/ Approved/).waitFor();
  await p.setViewportSize({ width: 390, height: 844 });
  await snap("11-mobile");
  assert(
    await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
  );
  console.log("PASS", url);
} finally {
  await browser.close();
}
