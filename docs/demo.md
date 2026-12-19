# Two-minute demo

Start the default Compose stack, open http://localhost:5173, and submit `https://github.com/sindresorhus/p-limit`. Wait for the analysis to complete.

| Time | Action | Explain |
|---|---|---|
| 0:00-0:15 | Show repository submission and recent analyses | A new developer needs to understand unfamiliar code before making a change. |
| 0:15-0:35 | Open a completed analysis | Source is cloned under limits and parsed without execution; counts describe supported source files only. |
| 0:35-0:55 | Open Graph; filter `index`; select `index.js` | Nodes represent files and symbols; edges are inferred static relationships. |
| 0:55-1:20 | Open Impact; search `index.js` | Reverse reachability suggests where a change may matter. Missing edges and runtime behavior are outside the guarantee. |
| 1:20-1:40 | Open Smells | Findings include measured values and configured thresholds, not automatic judgments of code quality. |
| 1:40-2:00 | Return to Overview; point out provider and limitations | The app remains useful without inference. Generated language is not a substitute for graph evidence. |

## Recording and screenshots

The README screenshots come from the running app. To record a fresh walkthrough locally:

```bash
cd frontend
npm ci
npx playwright install chromium
npm run demo
```

The recorder requires an already completed `sindresorhus/p-limit` analysis. It never intercepts API requests or executes repository code. It captures desktop/mobile PNGs, a short WebM walkthrough, and a JSON record with snapshot ID and capture time in `docs/media/`. The two-minute script above is for a narrated presentation; the automated clip is shorter and has no narration.

The separate `npm run test:e2e` suite uses explicitly synthetic API fixtures to test UI states. Those tests are not the source of the README screenshots. Browser recording follows [Playwright's video lifecycle](https://playwright.dev/docs/videos); test server setup follows [its web-server guide](https://playwright.dev/docs/test-webserver).
