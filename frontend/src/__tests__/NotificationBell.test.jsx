// US34: notification bell
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

vi.mock('../api', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  setActiveGroupId: vi.fn(),
}))

import axios, { setActiveGroupId } from '../api'
import NotificationBell, { describeTarget } from '../components/NotificationBell'

const note = (id, message, extra = {}) => ({
  id, message, kind: 'bill_added', read: false, group_id: 7, bill_id: 3, created_at: '2026-11-01T10:00:00', ...extra,
})

const renderBell = () => render(<MemoryRouter><NotificationBell /></MemoryRouter>)

describe('NotificationBell (US34)', () => {
  it('shows the unread count on the bell', async () => {
    axios.get.mockResolvedValue({ data: { notifications: [note(2, 'Bob added "Taxi"'), note(1, 'x')], unread_count: 2 } })

    renderBell()

    expect((await screen.findByTestId('bell-badge')).textContent).toBe('2')
  })

  it('hides the badge when everything is read', async () => {
    axios.get.mockResolvedValue({ data: { notifications: [], unread_count: 0 } })

    renderBell()

    await waitFor(() => expect(axios.get).toHaveBeenCalled())
    expect(screen.queryByTestId('bell-badge')).toBeNull()
  })

  it('opens the list, and marks everything read', async () => {
    axios.get.mockResolvedValue({ data: { notifications: [note(2, 'Bob added "Taxi" ($20.00)')], unread_count: 1 } })
    axios.post.mockResolvedValue({ data: {} })
    renderBell()
    await screen.findByTestId('bell-badge')

    await userEvent.click(screen.getByRole('button', { name: /Notifications/ }))
    expect(screen.getByText('Bob added "Taxi" ($20.00)')).toBeTruthy()
    await userEvent.click(screen.getByRole('button', { name: 'Mark all read' }))

    expect(axios.post).toHaveBeenCalledWith('/api/notifications/read-all')
  })

  it('clicking a notification marks it read and switches to that group', async () => {
    axios.get.mockResolvedValue({ data: { notifications: [note(9, 'Bob added "Taxi"')], unread_count: 1 } })
    axios.post.mockResolvedValue({ data: {} })
    renderBell()
    await screen.findByTestId('bell-badge')

    await userEvent.click(screen.getByRole('button', { name: /Notifications/ }))
    await userEvent.click(screen.getByText('Bob added "Taxi"'))

    expect(axios.post).toHaveBeenCalledWith('/api/notifications/9/read')
    expect(setActiveGroupId).toHaveBeenCalledWith(7)
  })

  it('routes payment notifications to the balance page and bill ones to bills', () => {
    expect(describeTarget({ kind: 'payment_requested' })).toBe('/balance')
    expect(describeTarget({ kind: 'bill_added', bill_id: 1 })).toBe('/bills')
  })
})
