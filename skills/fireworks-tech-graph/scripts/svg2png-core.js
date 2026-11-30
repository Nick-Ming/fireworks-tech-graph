#!/usr/bin/env node
// PNG export via puppeteer-core + an already-installed system browser.
//
// Why this exists: the bundled svg2png.js hardcodes require("puppeteer"), which
// forces a ~200 MB bundled-Chromium download, and cairosvg cannot load
// libcairo-2.dll on Windows. This path uses puppeteer-core against the Chrome
// or Edge already on the machine.
//
//   npm install puppeteer-core            (from the repo root)
//   set FIREWORKS_PUPPETEER_PATH to chrome.exe or msedge.exe
//   node scripts/svg2png-core.js <dir-containing-svgs>
//
// Optional: FIREWORKS_PNG_SCALE (deviceScaleFactor, default 2).

const fs = require("fs");
const path = require("path");
const puppeteer = require("puppeteer-core");

const CANDIDATES = [
  process.env.FIREWORKS_PUPPETEER_PATH,
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
].filter(Boolean);

const browserPath = CANDIDATES.find((candidate) => fs.existsSync(candidate));
if (!browserPath) {
  console.error("No browser found. Set FIREWORKS_PUPPETEER_PATH to chrome.exe or msedge.exe.");
  process.exit(1);
}

async function main() {
  const directory = path.resolve(process.argv[2] || ".");
  const scale = Number(process.env.FIREWORKS_PNG_SCALE || 2);
  const svgFiles = fs.readdirSync(directory).filter((file) => file.endsWith(".svg"));
  if (svgFiles.length === 0) {
    console.error(`No .svg files in ${directory}`);
    process.exit(1);
  }

  const browser = await puppeteer.launch({
    executablePath: browserPath,
    headless: "new",
    args: ["--no-sandbox", "--disable-setuid-sandbox"],
  });

  try {
    for (const file of svgFiles) {
      const svgPath = path.join(directory, file);
      const pngPath = svgPath.replace(/\.svg$/, ".png");
      const svgContent = fs.readFileSync(svgPath, "utf8");
      const widthMatch = svgContent.match(/width="(\d+)/);
      const heightMatch = svgContent.match(/height="(\d+)/);
      const viewBoxMatch = svgContent.match(/viewBox="[^"]*\s(\d+)\s(\d+)"/);
      const width = widthMatch ? Number(widthMatch[1]) : viewBoxMatch ? Number(viewBoxMatch[1]) : 1200;
      const height = heightMatch ? Number(heightMatch[1]) : viewBoxMatch ? Number(viewBoxMatch[2]) : 800;
      const page = await browser.newPage();

      await page.setViewport({ width, height, deviceScaleFactor: scale });
      await page.setContent(
        `<html><body style="margin:0;background:transparent"><img src="data:image/svg+xml;base64,${Buffer.from(svgContent).toString("base64")}" width="${width}" height="${height}"></body></html>`,
        // "load" plus an explicit decode: the image is an inline data URI, so there is no network to
        // go idle, and "networkidle0" ran past its 30 s default on Windows for large diagrams.
        { waitUntil: "load", timeout: 120000 },
      );
      await page.evaluate(() => Promise.all(Array.from(document.images, (img) => img.decode())));
      await page.screenshot({ path: pngPath, type: "png", omitBackground: true });
      await page.close();
      console.log(`Done: ${file} -> ${path.basename(pngPath)} (${width}x${height} @${scale}x)`);
    }
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
