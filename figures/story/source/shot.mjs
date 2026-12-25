// Render the story figures. Run from this folder: npm i playwright-core && node shot.mjs
// Set CHROME to the path of Chrome if it is not found.
import {chromium} from 'playwright-core';
import {pathToFileURL} from 'url';
import {mkdirSync} from 'fs';
const page = pathToFileURL(process.cwd() + '/figs.html').href;
const names = process.env.ONLY ? process.env.ONLY.split(',') : ['hero','before','quad','map','robust','zooms','gradient','species','sensitivity','independence'];
mkdirSync('out', {recursive: true});
const browser = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME} : {channel: 'chrome'});
for (const mobile of [false, true]) {
  const p = await browser.newPage({viewport: {width: mobile ? 390 : 850, height: 900}, deviceScaleFactor: mobile ? 2.4 : 2});
  for (const n of names) {
    await p.goto(`${page}?p=${n}${mobile ? '&m' : ''}`);
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(250);
    await p.locator('#f').screenshot({path: `out/${n}${mobile ? '-mobile' : ''}.png`, omitBackground: true});
  }
}
await browser.close();
