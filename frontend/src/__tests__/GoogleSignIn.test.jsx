// US13: Social login button
import { render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('../api', () => ({
  default: { get: vi.fn(), post: vi.fn() },
  storeSession: vi.fn((payload) => ({ ...payload.user, token: payload.token })),
}))

import axios from '../api'
import GoogleSignIn from '../components/GoogleSignIn'

afterEach(() => { delete window.google })

describe('GoogleSignIn (US13)', () => {
  it('explains how to enable Google login when the server is not configured', async () => {
    axios.get.mockResolvedValue({ data: { google: { enabled: false, client_id: null } } })

    render(<GoogleSignIn onSuccess={vi.fn()} />)

    expect(await screen.findByText(/not configured/i)).toBeTruthy()
  })

  it('renders the Google button and signs in with the credential Google returns', async () => {
    const google = { accounts: { id: { initialize: vi.fn(), renderButton: vi.fn() } } }
    window.google = google
    axios.get.mockResolvedValue({ data: { google: { enabled: true, client_id: 'abc.apps.googleusercontent.com' } } })
    axios.post.mockResolvedValue({ data: { user: { id: 1, name: 'Ada' }, token: 'tok-1' } })
    const onSuccess = vi.fn()

    render(<GoogleSignIn onSuccess={onSuccess} />)

    await waitFor(() => expect(google.accounts.id.renderButton).toHaveBeenCalled())
    const config = google.accounts.id.initialize.mock.calls[0][0]
    expect(config.client_id).toBe('abc.apps.googleusercontent.com')

    await config.callback({ credential: 'google-id-token' })

    expect(axios.post).toHaveBeenCalledWith('/api/auth/social/google', { credential: 'google-id-token' })
    await waitFor(() => expect(onSuccess).toHaveBeenCalledWith({ id: 1, name: 'Ada', token: 'tok-1' }))
  })

  it('shows the server error when Google sign-in is rejected', async () => {
    const google = { accounts: { id: { initialize: vi.fn(), renderButton: vi.fn() } } }
    window.google = google
    axios.get.mockResolvedValue({ data: { google: { enabled: true, client_id: 'abc' } } })
    axios.post.mockRejectedValue({ response: { data: { error: 'Your Google email address is not verified.' } } })
    const onSuccess = vi.fn()

    render(<GoogleSignIn onSuccess={onSuccess} />)
    await waitFor(() => expect(google.accounts.id.initialize).toHaveBeenCalled())
    await google.accounts.id.initialize.mock.calls[0][0].callback({ credential: 'x' })

    expect((await screen.findByRole('alert')).textContent).toMatch(/not verified/)
    expect(onSuccess).not.toHaveBeenCalled()
  })
})
