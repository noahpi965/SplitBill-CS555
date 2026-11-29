// US33: comments on a bill card
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

const state = vi.hoisted(() => ({ user: { name: 'Bob', token: 't' } }))
vi.mock('../api', () => ({
  default: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
  getStoredUser: () => state.user,
}))

import axios from '../api'
import BillComments from '../components/BillComments'

const comment = (id, name, text, mine = false) => ({
  id, bill_id: 5, name, text, mine, avatar: null, created_at: '2026-11-01T10:00:00',
})

const renderComments = (props = {}) =>
  render(<MemoryRouter><BillComments billId={5} {...props} /></MemoryRouter>)

describe('BillComments (US33)', () => {
  it('asks signed-out visitors to log in', () => {
    state.user = null
    renderComments()

    expect(screen.getByText(/to read and write comments/i)).toBeTruthy()
    expect(axios.get).not.toHaveBeenCalled()
    state.user = { name: 'Bob', token: 't' }
  })

  it('lists existing comments and reports the count', async () => {
    axios.get.mockResolvedValue({ data: { comments: [comment(1, 'Alice', 'Looks right'), comment(2, 'Bob', 'Thanks', true)] } })
    const onCountChange = vi.fn()

    renderComments({ onCountChange })

    expect(await screen.findByText('Looks right')).toBeTruthy()
    expect(screen.getByText('Thanks')).toBeTruthy()
    expect(onCountChange).toHaveBeenCalledWith(2)
    // Only my own comment can be deleted.
    expect(screen.getAllByLabelText('Delete comment')).toHaveLength(1)
  })

  it('posts a new comment and reloads the thread', async () => {
    axios.get.mockResolvedValueOnce({ data: { comments: [] } })
      .mockResolvedValueOnce({ data: { comments: [comment(3, 'Bob', 'I had the salad', true)] } })
    axios.post.mockResolvedValue({ data: {} })
    renderComments()
    await screen.findByText(/No comments yet/)

    await userEvent.type(screen.getByLabelText('Add a comment'), 'I had the salad')
    await userEvent.click(screen.getByRole('button', { name: 'Post' }))

    expect(axios.post).toHaveBeenCalledWith('/api/bills/5/comments', { text: 'I had the salad' })
    expect(await screen.findByText('I had the salad')).toBeTruthy()
  })

  it('does not allow posting an empty comment', async () => {
    axios.get.mockResolvedValue({ data: { comments: [] } })
    renderComments()
    await screen.findByText(/No comments yet/)

    expect(screen.getByRole('button', { name: 'Post' }).disabled).toBe(true)
  })

  it('shows the API error if posting fails', async () => {
    axios.get.mockResolvedValue({ data: { comments: [] } })
    axios.post.mockRejectedValue({ response: { data: { error: 'You are not a member of this group.' } } })
    renderComments()
    await screen.findByText(/No comments yet/)

    await userEvent.type(screen.getByLabelText('Add a comment'), 'hi')
    await userEvent.click(screen.getByRole('button', { name: 'Post' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toMatch(/not a member/))
  })
})
