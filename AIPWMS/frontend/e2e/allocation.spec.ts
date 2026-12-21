import { test, expect } from '@playwright/test'

test('allocation investigation journey', async ({ page }) => {
  await page.route('**/api/dashboard/summary', (route) =>
    route.fulfill({ json: {
      monitored_orders: 2,
      allocation_exceptions: 1,
      generation_shortages: 1,
      interface_failures: 1,
      delayed_processing: 0,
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
      json: { investigation_id: 'INV-E2E-ALLOC', status: 'COMPLETED' },
    }),
  )
  await page.route('**/api/investigations/INV-E2E-ALLOC', (route) =>
    route.fulfill({
      json: {
        investigation_id: 'INV-E2E-ALLOC',
        status: 'COMPLETED',
        objective: 'allocation',
        iteration: 1,
        tool_calls: 2,
        agent_results: {},
        report: {
          summary: 'Allocation shortage investigation completed.',
          root_cause_assessment: 'INSUFFICIENT_AVAILABLE_STOCK',
          operational_impact: 'Human review required.',
          recovery_eligibility: { reallocation: true, reprocessing: false },
          recommendations: ['Review stock availability.'],
        },
        trace: [],
        history: [],
      },
    }),
  )
  await page.route('**/api/investigations/INV-E2E-ALLOC/trace', (route) =>
    route.fulfill({
      json: {
        investigation_id: 'INV-E2E-ALLOC',
        trace: [{
          investigation_id: 'INV-E2E-ALLOC',
          agent_name: 'ALLOCATION_AGENT',
          activity: 'TOOL_CALL',
          tool_name: 'get_order_allocation_details',
          arguments: { order_id: 'SYN-ALLOC-001' },
          status: 'SUCCESS',
          result_summary: { record_count: 2 },
          iteration: 1,
          duration_ms: 12,
          timestamp: '2026-12-21T17:00:00Z',
        }],
      },
    }),
  )

  await page.goto('/')
  await expect(page.getByText('Warehouse Investigation Console')).toBeVisible()
  await page.getByLabel('Investigation type').selectOption('allocation')
  await page.getByLabel('Order ID').fill('SYN-ALLOC-001')
  await page.getByRole('button', { name: 'Start investigation' }).click()

  await expect(page.getByText('INV-E2E-ALLOC')).toBeVisible()
  await expect(page.getByText('Allocation shortage investigation completed.')).toBeVisible()
  await expect(page.getByText('INSUFFICIENT_AVAILABLE_STOCK')).toBeVisible()
})
