#!/usr/bin/env node

import { mkdir, stat } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

import puppeteer from "puppeteer";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const fixturePath = resolve(root, "fixtures/palette-coverage.html");
const outputPath = resolve(root, "assets/inkdrop-preview.webp");
const checkOnly = process.argv.includes("--check");

const requiredTokens = [
  "--note-list-view-item-notebook-color",
  "--page-background",
  "--tag-dark-red-text-color",
  "--tag-dark-green-background-color",
  "--tag-dark-blue-active-border-color",
  "--task-progress-view-background-color",
  "--task-progress-view-completed-color",
  "--task-icon-completed",
  "--syntax-name-standard-color",
  "--mde-preview-codeblock-border-color",
  "--mermaid-node-shadow",
  "--mermaid-em-processor-background-color",
  "--mermaid-em-processor-border-color",
  "--mermaid-em-read-model-background-color",
  "--mermaid-em-read-model-border-color",
  "--mermaid-em-command-background-color",
  "--mermaid-em-command-border-color",
  "--mermaid-em-event-background-color",
  "--mermaid-em-event-border-color",
  "--mermaid-wardley-evolution-color",
  "--mermaid-cynefin-cliff-color",
  "--mermaid-cynefin-complex-background-color",
  "--mermaid-cynefin-complicated-background-color",
  "--mermaid-cynefin-chaotic-background-color",
  "--mermaid-cynefin-clear-background-color",
  "--mermaid-cynefin-confusion-background-color",
];

async function inspectFixture(page) {
  return page.evaluate(tokens => {
    const rootStyle = getComputedStyle(document.documentElement);
    const tokenValues = Object.fromEntries(
      tokens.map(token => [token, rootStyle.getPropertyValue(token).trim()]),
    );
    const probes = [...document.querySelectorAll("[data-palette-probe]")].map(
      element => ({
        name: element.getAttribute("data-palette-probe"),
        background: getComputedStyle(element).backgroundColor,
        border: getComputedStyle(element).borderColor,
        fill: getComputedStyle(element).fill,
        filter: getComputedStyle(element).filter,
      }),
    );
    return {
      notebookLabels: document.querySelectorAll("[data-notebook-label]").length,
      probes,
      acrylic: document.body.classList.contains("acrylic-window"),
      ready: document.querySelector("[data-fixture-ready]") !== null,
      tokenValues,
    };
  }, requiredTokens);
}

async function main() {
  const browser = await puppeteer.launch({
    args: ["--no-sandbox"],
    headless: true,
  });

  try {
    const page = await browser.newPage();
    await page.setViewport({
      width: 1440,
      height: 960,
      deviceScaleFactor: 1,
    });
    await page.goto(pathToFileURL(fixturePath).href, { waitUntil: "load" });
    await page.waitForSelector("[data-fixture-ready]");
    await page.evaluate(() => document.fonts.ready);

    const fixture = await inspectFixture(page);
    if (!fixture.ready || !fixture.acrylic || fixture.notebookLabels < 2) {
      throw new Error("Inkdrop preview fixture did not render completely");
    }

    for (const token of requiredTokens) {
      const value = fixture.tokenValues[token];
      if (!value) throw new Error(`Missing computed token ${token}`);
      if (value.includes("hsl(")) {
        throw new Error(`Upstream HSL fallback remains for ${token}: ${value}`);
      }
    }

    for (const probe of fixture.probes) {
      const renderedValue =
        probe.fill !== "none" && probe.fill !== ""
          ? probe.fill
          : probe.background;
      if (!renderedValue || renderedValue === "rgba(0, 0, 0, 0)") {
        throw new Error(`Palette probe ${probe.name} did not render a color`);
      }
    }

    if (!checkOnly) {
      await mkdir(dirname(outputPath), { recursive: true });
      await page.screenshot({
        path: outputPath,
        type: "webp",
        quality: 86,
      });
      const image = await stat(outputPath);
      console.log(
        `Captured ${fileURLToPath(pathToFileURL(outputPath))} (${image.size} bytes)`,
      );
    } else {
      console.log("Inkdrop palette fixture check passed");
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error instanceof Error ? error.message : error);
  process.exitCode = 1;
});
