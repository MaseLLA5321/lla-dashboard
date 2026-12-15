// Builds the standalone dashboard page (unencrypted) from the dashboard source and CSV data.
// Usage: node build/build.mjs <dashboard index.html fragment> <data dir> <out file>
// The data dir must hold: calls_2026.csv gsc_daily_2026.csv sites.csv deployments_2026.csv gsc_pages_12mo.csv forms_2026.csv
// and optionally gsc_quality_weekly.csv (ranking-quality measures; built by build/build_rq.py from query-level Search Console data)
// and gsc_core_weekly.csv (core and broad search-term positions; built by build/build_core.py)
// NEVER commit the data dir or the unencrypted output; only the staticrypt-encrypted index.html goes in the repo.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const here = path.dirname(fileURLToPath(import.meta.url));
const [, , srcFile, dataDir, outFile] = process.argv;
if (!srcFile || !dataDir || !outFile) { console.error('usage: node build.mjs <index.html> <dataDir> <out>'); process.exit(1); }

const files = { calls: 'calls_2026.csv', gsc: 'gsc_daily_2026.csv', sites: 'sites.csv', deployments: 'deployments_2026.csv', gsc_pages: 'gsc_pages_12mo.csv', forms: 'forms_2026.csv', gsc_quality: 'gsc_quality_weekly.csv', gsc_core: 'gsc_core_weekly.csv' };
const optional = new Set(['gsc_quality', 'gsc_core']);
const emptyHeader = { gsc_quality: 'domain,week,impressions,p1_impressions,t20_impressions,t20_pos_sum,cw_weight,cw_pos_sum,terms\n', gsc_core: 'domain,week,group,term,impressions,position\n' };
const raw = {};
for (const [k, f] of Object.entries(files)) {
  const p = path.join(dataDir, f);
  if (!fs.existsSync(p) && optional.has(k)) { raw[k] = emptyHeader[k]; continue; }
  raw[k] = fs.readFileSync(p, 'utf8');
}

const fragment = fs.readFileSync(srcFile, 'utf8');
const d3src = fs.readFileSync(path.join(here, 'vendor', 'd3.min.js'), 'utf8');
const built = new Date().toLocaleString('en-US', { timeZone: 'America/Chicago', dateStyle: 'medium', timeStyle: 'short' }) + ' CT';

// Minimal stand-in for the dashboard runtime API the page uses (dash.calc / data / params / setParams / onData / colors).
const runtime = `
(function(){
  const raw = ${JSON.stringify(raw).replace(/</g, '\\u003c')};
  const ds = {}; for (const k in raw) ds[k] = d3.csvParse(raw[k]);
  const calcs = {}, out = {}, cbs = [];
  let params = { grain: 'month', mode: 'all', site: null, cat: 'Gutters' };
  try { const saved = JSON.parse(localStorage.getItem('gc-params') || 'null'); if (saved) params = { ...params, ...saved }; } catch (e) {}
  const css = (n, f) => (getComputedStyle(document.documentElement).getPropertyValue(n).trim() || f);
  window.dash = {
    calc(id, def) { calcs[id] = def; },
    data(id) {
      if (ds[id]) return { status: 'ok', data: ds[id] };
      if (!(id in out)) { const c = calcs[id]; if (!c) return { status: 'error', data: [] }; out[id] = c.fn(...c.inputs.map((i) => this.data(i).data)); }
      return { status: 'ok', data: out[id] };
    },
    params() { return params; },
    setParams(p) { params = { ...params, ...p }; try { localStorage.setItem('gc-params', JSON.stringify(params)); } catch (e) {} cbs.forEach((f) => f()); },
    onData(f) { cbs.push(f); setTimeout(f, 0); },
    on() {}, onParams() {},
    get colors() { return [css('--c1', '#2a6fdb'), css('--c2', '#d9822b'), css('--c3', '#1a9e77'), css('--c4', '#7a5cc7')]; }
  };
})();`;

const page = `<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<link rel="manifest" href="/manifest.webmanifest"><link rel="apple-touch-icon" href="/icons/apple-touch-icon.png"><link rel="icon" type="image/png" sizes="32x32" href="/icons/favicon-32.png">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="LLA Stats">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="theme-color" content="#f6f5f2" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#161615" media="(prefers-color-scheme: dark)">
<meta name="robots" content="noindex, nofollow">
<title>LLA Stats</title>
<style>
:root{
  --color-bg:#f6f5f2;--color-panel:#ffffff;--color-fg:#1d1d1b;--color-fg-muted:#6b6a66;--color-border-line:#e2e0da;
  --color-ok:#1a7f4b;--color-bad:#b42318;--color-accent:#2a6fdb;--cds-text-secondary:#6b6a66;
  --cds-chart-muted:#b9b7b0;--cds-chart-grid:#ecebe6;--cds-chart-axis:#8a8984;--cds-chart-reference:#2a6fdb;--cds-chart-status-critical:#b42318;
  --cds-surface-popover:#ffffff;--cds-shadow-popover:0 4px 16px rgba(0,0,0,.12);--cds-border:#e2e0da;
  --cds-pad-xs:4px;--cds-pad-sm:8px;--cds-pad-md:12px;--cds-pad-lg:16px;
  --cds-gap-xs:4px;--cds-gap-sm:8px;--cds-gap-md:12px;--cds-gap-lg:20px;
  --cds-radius:10px;--cds-font-size-caption:12.5px;--cds-font-size-body:15px;--cds-font-size-heading:18px;--cds-font-size-title:28px;
  --cds-font-weight-medium:600;--cds-dur-slow:300ms;
  --font-anthropic-sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  --font-anthropic-serif:Georgia,"Times New Roman",serif;
  --c1:#2a6fdb;--c2:#d9822b;--c3:#1a9e77;--c4:#7a5cc7;
  color-scheme:light;
}
@media (prefers-color-scheme: dark){:root{
  --color-bg:#161615;--color-panel:#1f1f1d;--color-fg:#ecebe7;--color-fg-muted:#a3a29c;--color-border-line:#34332f;
  --color-ok:#4cc38a;--color-bad:#f2796b;--color-accent:#6ea2ff;--cds-text-secondary:#a3a29c;
  --cds-chart-muted:#55544f;--cds-chart-grid:#2b2a27;--cds-chart-axis:#8f8e88;--cds-chart-reference:#6ea2ff;--cds-chart-status-critical:#f2796b;
  --cds-surface-popover:#262624;--cds-shadow-popover:0 4px 16px rgba(0,0,0,.5);--cds-border:#34332f;
  --c1:#6ea2ff;--c2:#f0a35e;--c3:#4cc38a;--c4:#a88bf0;color-scheme:dark;
}}
html,body{margin:0;background:var(--color-bg);color:var(--color-fg);}
body{padding:max(20px, calc(env(safe-area-inset-top) + 8px)) max(16px, env(safe-area-inset-right)) max(40px, env(safe-area-inset-bottom)) max(16px, env(safe-area-inset-left));}
#dash-root{max-width:1280px;margin:0 auto;}
.dash-skeleton{color:transparent!important;background:var(--color-border-line);border-radius:6px;animation:pulse 1.2s ease-in-out infinite;}
@keyframes pulse{50%{opacity:.5}}
.built{max-width:1280px;margin:24px auto 0;font:12px var(--font-anthropic-sans);color:var(--color-fg-muted);}
@media (max-width:600px){:root{--cds-font-size-title:23px}body{padding:max(14px, calc(env(safe-area-inset-top) + 6px)) 12px max(32px, env(safe-area-inset-bottom))}}
</style>
<script>${d3src}</script>
<script>${runtime}</script>
</head><body>
<div id="dash-root">${fragment}</div>
<p class="built">Updated ${built}</p>
</body></html>`;

fs.mkdirSync(path.dirname(outFile), { recursive: true });
fs.writeFileSync(outFile, page);
console.log('built', outFile, (page.length / 1024).toFixed(0) + ' KB');
