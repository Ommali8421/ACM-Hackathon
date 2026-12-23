import { expect, test } from '@playwright/test';

test('flagship 5-stage demo flow end to end', async ({ page }) => {
  await page.goto('/');

  // Reset to healthy baseline via API first for determinism
  const resetRes = await page.request.post('http://localhost:8000/api/v1/incidents/reset');
  expect(resetRes.ok()).toBeTruthy();

  await page.reload();
  await expect(page.getByText('Executive Finance Dashboard').first()).toBeVisible();
  await expect(page.getByText(/Trusted/i).first()).toBeVisible();

  // Inject volume drop via Simulate dropdown
  await page.getByRole('button', { name: /Simulate/i }).click();
  await page.getByRole('menuitem', { name: /Volume drop/i }).click();
  await expect(page.getByText(/Active incident:/i)).toBeVisible();

  // Select exec_finance_dashboard node in the lineage graph and verify Trust degrades for Executive Financial Reporting
  await page.locator('.react-flow__node', { hasText: 'Executive Finance Dashboard' }).click();
  await expect(page.getByText(/Not trusted/i).first()).toBeVisible();

  // Open Diagnose tab and confirm uncertainty note is always visible
  await page.getByRole('tab', { name: /Diagnose/i }).click();
  await expect(page.getByText(/Plausible, evidence-supported, not proof/i)).toBeVisible();
  await expect(page.getByText(/Uncertainty caveat:/i).first()).toBeVisible();

  // Navigate to Governance queue and submit a review
  await page.getByRole('link', { name: /Governance/i }).first().click();
  await page.getByRole('button', { name: /^Review$/i }).first().click();
  await page.getByLabel(/Approve/i).check();
  await page.getByLabel(/Reviewer name/i).fill('e2e.reviewer');
  await page.getByLabel(/Review note/i).fill('Verified incident via Playwright E2E.');
  await page.getByRole('button', { name: /Submit decision/i }).click();
  await expect(page.getByText(/Reviewed by e2e\.reviewer/i)).toBeVisible();

  // Verify audit log entry
  await page.getByRole('link', { name: /Audit Log/i }).first().click();
  await expect(page.getByText(/finding_reviewed/i).first()).toBeVisible();

  // Reset back to healthy baseline
  await page.getByRole('button', { name: /Reset Estate/i }).click();
  await page.getByRole('button', { name: /Confirm reset/i }).click();
});
