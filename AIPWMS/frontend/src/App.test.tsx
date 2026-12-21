import '@testing-library/jest-dom/vitest'
import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import App from './App'

vi.mock('./api', () => ({
  apiGet: vi.fn(async (path: string) => {
    if (path === '/api/dashboard/summary') {
      return {
        monitored_orders: 2,
        allocation_exceptions: 1,
        generation_shortages: 1,
        interface_failures: 3,
        delayed_processing: 1,
        active_investigations: 0,
        recent_investigations: [],
      }
    }
    return { status: 'healthy', database: 'available' }
  }),
  apiPost: vi.fn(),
}))

test('renders operational dashboard and investigation form', async () => {
  render(<App />)
  expect(await screen.findByText('Warehouse Investigation Console')).toBeInTheDocument()
  expect(screen.getByText('New investigation')).toBeInTheDocument()
  expect(screen.getByText('Execution trace')).toBeInTheDocument()
  expect(screen.getByText('Oracle healthy')).toBeInTheDocument()
})
