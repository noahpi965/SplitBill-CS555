// US36: personal spending analytics page
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

const state = vi.hoisted(() => ({ user: { name: 'Alice', token: 't' } }))
vi.mock('../api', () => ({
  default: { get: vi.fn() },
  getStoredUser: () => state.user,
}))

import axios from '../api'
import Analytics from '../pages/Analytics'

const report = (overrides = {}) => ({
  year: 2026, month: 10, user: 'Alice', total: 40, bill_count: 2, paid_total: 90,
  top_category: 'Food', previous_total: 10, change_percent: 300,
  biggest_expense: { title: 'Dinner', date: '2026-10-05', amount: 30, category: 'Food' },
  categories: [
    { category: 'Food', amount: 30, percent: 75 },
    { category: 'Transport', amount: 10, percent: 25 },
  ],
  by_group: [{ group_id: 1, group: 'Apartment', amount: 40 }],
  trend: [1, 2, 3, 4, 5, 6].map(m => ({ year: 2026, month: m + 4 > 12 ? m - 8 : m + 4, label: `M${m}`, total: m * 5 })),
  ...overrides,
})

const renderPage = () => render(<MemoryRouter><Analytics /></MemoryRouter>)

describe('Analytics (US36)', () => {
  it('shows personal totals, change vs last month and the category split', async () => {
    axios.get.mockResolvedValue({ data: report() })

    renderPage()

    expect((await screen.findByTestId('personal-total')).textContent).toBe('$40.00')
    expect(screen.getByText(/300% vs last month/)).toBeTruthy()
    expect(screen.getByText('75%')).toBeTruthy()
    expect(screen.getAllByText('$90.00').length).toBeGreaterThan(0)
    expect(screen.getAllByText(/Food/).length).toBeGreaterThan(0)
  })

  it('shows an empty state for a month without expenses', async () => {
    axios.get.mockResolvedValue({ data: report({
      total: 0, bill_count: 0, categories: [], by_group: [], biggest_expense: null,
      top_category: null, change_percent: null, previous_total: 0,
      message: 'No personal expenses recorded for this period',
    }) })

    renderPage()

    expect(await screen.findByText(/No personal expenses recorded/)).toBeTruthy()
    expect(screen.getByText('No data for last month')).toBeTruthy()
  })

  it('asks signed-out visitors to log in', () => {
    state.user = null

    renderPage()

    expect(screen.getByText(/to see your personal spending/)).toBeTruthy()
    state.user = { name: 'Alice', token: 't' }
  })
})
