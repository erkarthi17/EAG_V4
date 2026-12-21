import { test, expect } from '@playwright/test'

test('interface investigation journey', async ({ page }) => {
  await page.route('**/api/dashboard/summary', (route) =>
    route.fulfill({ json: {
      monitored_orders: 5,
      allocation_exceptions: 0,
      generation_shortages: 0,
      interface_failures: 2,
      delayed_processing: 1,
      active_investigations: 0,
      recent_investigations: [],
    } }),
  )
  await page.route('**/api/health/database', (route) =>
    route.fulfill({ json: { status: 'healthy', database: 'available' } }),
  )
  await page.route('**/api/investigations', (route) =>
    route.fulfill({
      status: 202,
      json: { investigation_id: 'INV-E2E-IF', status: 'COMPLETED' },
    }),
  )
  await page.route('**/api/investigations/INV-E2E-IF', (route) =>
    route.fulfill({
      json: {
        investigation_id: 'INV-E2E-IF',
        status: 'COMPLETED',
        objective: 'interface',
        iteration: 1,
        tool_calls: 2,
        agent_results: {},
        report: {
          summary: 'Interface processing investigation completed.',
          root_cause_assessment: 'CONN_TIMEOUT',
          operational_impact: 'Inbound order processing may be delayed.',
          recovery_eligibility: { reallocation: false, reprocessing: true },
          recommendations: ['Evaluate transient retry controls.'],
        },
        trace: [],
        history: [],
      },
    }),
  )
  await page.route('**/api/investigations/INV-E2E-IF/trace', (route) =>
    route.fulfill({
      json: {
        investigation_id: 'INV-E2E-IF',
        trace: [{
          investigation_id: 'INV-E2E-IF',
          agent_name: 'INTERFACE_MONITORING_AGENT',
          activity: 'LLM_REQUEST',
          tool_name: null,
          arguments: {},
          status: 'SUCCESS',
          result_summary: { stage: 'final_report' },
          iteration: 2,
          duration_ms: null,
          timestamp: '2026-12-21T17:01:00Z',
        }],
      },
    }),
  )

  await page.goto('/')
  await page.getByLabel('Investigation type').selectOption('interface')
  await page.getByLabel('Interface header ID').fill('IF-SYN-002')
  await page.getByRole('button', { name: 'Start investigation' }).click()

  await expect(page.getByText('INV-E2E-IF')).toBeVisible()
  await expect(page.getByText('Interface processing investigation completed.')).toBeVisible()
  await expect(page.getByText('CONN_TIMEOUT')).toBeVisible()
})
