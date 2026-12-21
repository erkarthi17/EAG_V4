import { test, expect } from '@playwright/test'

test('cross-module investigation journey', async ({ page }) => {
  await page.route('**/api/dashboard/summary', (route) =>
    route.fulfill({ json: {
      monitored_orders: 2,
      allocation_exceptions: 1,
      generation_shortages: 1,
      interface_failures: 1,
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
      json: { investigation_id: 'INV-E2E-CROSS', status: 'COMPLETED' },
    }),
  )
  await page.route('**/api/investigations/INV-E2E-CROSS', (route) =>
    route.fulfill({
      json: {
        investigation_id: 'INV-E2E-CROSS',
        status: 'COMPLETED',
        objective: 'cross-module',
        iteration: 2,
        tool_calls: 4,
        agent_results: {},
        report: {
          summary: 'Cross-module allocation and interface investigations completed.',
          root_cause_assessment: 'Allocation: INSUFFICIENT_AVAILABLE_STOCK; Interface: CONN_TIMEOUT',
          operational_impact: 'Human review required.',
          recovery_eligibility: { reallocation: true, reprocessing: true },
          recommendations: ['Coordinate stock review and transient retry review.'],
        },
        trace: [],
        history: [],
      },
    }),
  )
  await page.route('**/api/investigations/INV-E2E-CROSS/trace', (route) =>
    route.fulfill({
      json: {
        investigation_id: 'INV-E2E-CROSS',
        trace: [
          {
            investigation_id: 'INV-E2E-CROSS',
            agent_name: 'SUPERVISOR',
            activity: 'AGENT_SELECTED',
            tool_name: null,
            arguments: {},
            status: 'SUCCESS',
            result_summary: { selected_agent: 'ALLOCATION_AGENT' },
            iteration: 1,
            duration_ms: null,
            timestamp: '2026-12-21T17:02:00Z',
          },
          {
            investigation_id: 'INV-E2E-CROSS',
            agent_name: 'SUPERVISOR',
            activity: 'AGENT_SELECTED',
            tool_name: null,
            arguments: {},
            status: 'SUCCESS',
            result_summary: { selected_agent: 'INTERFACE_MONITORING_AGENT' },
            iteration: 2,
            duration_ms: null,
            timestamp: '2026-12-21T17:02:01Z',
          },
        ],
      },
    }),
  )

  await page.goto('/')
  await page.getByLabel('Investigation type').selectOption('cross-module')
  await page.getByLabel('Order ID').fill('SYN-ALLOC-001')
  await page.getByLabel('Interface header ID').fill('IF-SYN-002')
  await page.getByRole('button', { name: 'Start investigation' }).click()

  await expect(page.getByText('INV-E2E-CROSS')).toBeVisible()
  await expect(page.getByText('Cross-module allocation and interface investigations completed.')).toBeVisible()
  await expect(page.getByText(/Allocation: INSUFFICIENT_AVAILABLE_STOCK/)).toBeVisible()
})
