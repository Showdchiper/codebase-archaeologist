import { test, expect, type Page } from '@playwright/test';

const repo = {
  id: 'fixture', github_url: 'https://github.com/example/project.git',
  status: 'completed', stage: 'completed', progress: 100, error: null,
  file_count: 2, created_at: '2026-12-19T00:00:00Z', updated_at: '2026-12-19T00:00:00Z',
};
const graph = {
  nodes: [
    { id: 'a.py', name: 'a.py', path: 'a.py', kind: 'Module', lines: 5, nesting: 0, start_line: 1, fan_in: 0, fan_out: 1 },
    { id: 'b.py', name: 'b.py', path: 'b.py', kind: 'Module', lines: 4, nesting: 0, start_line: 1, fan_in: 1, fan_out: 0 },
  ],
  edges: [{ source: 'a.py', target: 'b.py', kind: 'IMPORTS' }],
};
const summary = { text: 'Two modules with one inferred dependency.', provider: 'rule-based', model: 'structural-v1', evidence_hash: 'fixture' };

async function mockApi(page: Page) {
  await page.route(url => url.pathname.startsWith('/api/'), async route => {
    const url = new URL(route.request().url());
    let data: unknown;
    if (url.pathname === '/api/repos') data = route.request().method() === 'POST' ? { ...repo, id: 'retry' } : [];
    else if (url.pathname.endsWith('/status')) data = repo;
    else if (url.pathname.endsWith('/graph')) data = graph;
    else if (url.pathname.endsWith('/summary')) data = summary;
    else if (url.pathname.endsWith('/smells')) data = [];
    else if (url.pathname.endsWith('/impact')) data = { target: 'b.py', hits: [{ ...graph.nodes[0], depth: 1 }], modules: [graph.nodes[0]] };
    else throw new Error(`Unexpected test request: ${url.pathname}`);
    await route.fulfill({ json: data });
  });
}

test.beforeEach(async ({ page }) => mockApi(page));

test('empty list and keyboard submission show actionable API errors', async ({ page }) => {
  await page.route('**/api/repos', route => route.request().method() === 'POST'
    ? route.fulfill({ status: 400, json: { detail: 'Use a public GitHub repository URL' } })
    : route.fulfill({ json: [] }));
  await page.goto('/');
  await expect(page.getByText('No repositories yet. Submit a URL to begin.')).toBeVisible();
  await page.getByLabel('GitHub repository URL').fill('https://example.com/a/b');
  await page.getByLabel('GitHub repository URL').press('Enter');
  await expect(page.getByRole('alert')).toContainText('Use a public GitHub repository URL');
});

test('running analysis polls to completion and explains fallback', async ({ page }) => {
  let polls = 0;
  await page.route('**/api/repos/fixture/status', route => route.fulfill({ json: ++polls === 1
    ? { ...repo, status: 'running', stage: 'parsing', progress: 30 } : repo }));
  await page.goto('/repos/fixture');
  await expect(page.getByRole('progressbar', { name: 'Analysis progress' })).toHaveAttribute('value', '30');
  await expect(page.getByRole('heading', { name: 'Architecture summary' })).toBeVisible();
  await expect(page.getByText('Rule-based structural summary. No language model was used.')).toBeVisible();
});

test('failed analysis can be retried as a new snapshot', async ({ page }) => {
  await page.route('**/api/repos/fixture/status', route => route.fulfill({ json: { ...repo, status: 'failed', stage: 'failed', error: 'Repository clone timed out' } }));
  await page.goto('/repos/fixture');
  await expect(page.getByRole('alert')).toContainText('Repository clone timed out');
  await page.getByRole('button', { name: 'Retry analysis' }).click();
  await expect(page).toHaveURL(/\/repos\/retry$/);
  await expect(page.getByRole('heading', { name: 'Architecture summary' })).toBeVisible();
});

test('graph selection, filtering, impact, and empty smells work', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/repos/fixture');
  await page.getByRole('button', { name: 'Graph', exact: true }).click();
  await page.getByLabel('Filter graph').fill('b.py');
  await page.getByLabel('Keyboard-accessible node selection').selectOption('b.py');
  await expect(page.getByRole('heading', { name: 'b.py', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Analyze impact', exact: true }).click();
  await expect(page.getByLabel('Target', { exact: true })).toHaveValue('b.py');
  await page.getByRole('button', { name: 'Analyze impact', exact: true }).click();
  await expect(page.getByText('1 affected nodes · 1 affected modules')).toBeVisible();
  await page.getByRole('button', { name: 'Smells', exact: true }).click();
  await expect(page.getByText('No threshold violations detected.')).toBeVisible();
  expect(errors).toEqual([]);
});

test('graph failure offers a working retry', async ({ page }) => {
  let unavailable = true;
  await page.route('**/api/repos/fixture/graph', route => unavailable
    ? route.fulfill({ status: 503, json: { detail: 'Data store unavailable' } })
    : route.fulfill({ json: graph }));
  await page.goto('/repos/fixture');
  await page.getByRole('button', { name: 'Graph', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('Data store unavailable');
  unavailable = false;
  await page.getByRole('button', { name: 'Retry graph' }).click();
  await expect(page.getByRole('heading', { name: 'Dependency graph' })).toBeVisible();
});

test('ambiguous impact target is visible and can be corrected', async ({ page }) => {
  await page.route('**/api/repos/fixture/impact?*', route => route.fulfill({ status: 409, json: { detail: 'Ambiguous target; use exact node ID' } }));
  await page.goto('/repos/fixture');
  await page.getByRole('button', { name: 'Impact', exact: true }).click();
  await page.getByLabel('Target', { exact: true }).fill('run');
  await page.getByRole('button', { name: 'Analyze impact', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('use exact node ID');
  await expect(page.getByLabel('Target', { exact: true })).toBeEnabled();
});

test('mobile overview and graph fit the viewport', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/repos/fixture');
  await expect(page.getByRole('heading', { name: 'Architecture summary' })).toBeVisible();
  await page.getByText('What this analysis can and cannot tell you').click();
  await expect(page.getByText(/An absent edge does not prove independence/)).toBeVisible();
  await page.getByRole('button', { name: 'Graph', exact: true }).click();
  await expect(page.getByLabel('Keyboard-accessible node selection')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
