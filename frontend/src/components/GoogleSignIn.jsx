import { useEffect, useRef, useState } from 'react'
import axios, { storeSession } from '../api'

const GSI_SRC = 'https://accounts.google.com/gsi/client'

function loadGoogleScript() {
  return new Promise((resolve, reject) => {
    if (window.google?.accounts?.id) return resolve(window.google)
    let script = document.querySelector(`script[src="${GSI_SRC}"]`)
    if (!script) {
      script = document.createElement('script')
      script.src = GSI_SRC
      script.async = true
      document.head.appendChild(script)
    }
    script.addEventListener('load', () => resolve(window.google))
    script.addEventListener('error', () => reject(new Error('Could not load Google Sign-In.')))
  })
}

// US13: "Continue with Google". The server tells us the client id (GOOGLE_CLIENT_ID),
// Google gives us an ID token, and the server verifies it and signs us in.
export default function GoogleSignIn({ onSuccess }) {
  const buttonRef = useRef(null)
  const [state, setState] = useState('loading') // loading | ready | disabled | error
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const { data } = await axios.get('/api/auth/providers')
        if (!data.google?.enabled) return !cancelled && setState('disabled')
        const google = await loadGoogleScript()
        if (cancelled) return
        google.accounts.id.initialize({
          client_id: data.google.client_id,
          callback: async ({ credential }) => {
            setError('')
            try {
              const res = await axios.post('/api/auth/social/google', { credential })
              onSuccess(storeSession(res.data))
            } catch (err) {
              setError(err.response?.data?.error || 'Google sign-in failed.')
            }
          },
        })
        google.accounts.id.renderButton(buttonRef.current, {
          theme: 'outline', size: 'large', text: 'continue_with', width: 320,
        })
        setState('ready')
      } catch (err) {
        if (!cancelled) { setState('error'); setError(err.message || 'Google sign-in is unavailable.') }
      }
    })()
    return () => { cancelled = true }
  }, [])

  return (
    <div className="social-login">
      <div className="divider"><span>or</span></div>
      <div ref={buttonRef} className="google-button" data-testid="google-button" />
      {state === 'disabled' && (
        <p className="muted">Google login is not configured. Set <code>GOOGLE_CLIENT_ID</code> on the server to enable it.</p>
      )}
      {error && <div className="alert alert-error" role="alert">{error}</div>}
    </div>
  )
}
