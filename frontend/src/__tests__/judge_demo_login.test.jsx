import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import LoginPage from '../pages/LoginPage'
import * as api from '../services/api'

const mockLogin = vi.fn()
const mockNavigate = vi.fn()

vi.mock('../hooks/useAuth', () => ({
  useAuth: () => ({
    user: null,
    login: mockLogin,
  }),
}))

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  }
})

describe('Continue as Guest (Demo) on LoginPage', () => {
  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
    mockLogin.mockReset()
    mockNavigate.mockReset()
  })

  it('renders compact Continue as Guest button without exposing credentials and logs in', async () => {
    vi.spyOn(api, 'fetchDemoAccount').mockResolvedValue({
      enabled: true,
      email: 'judge-demo@briefready.test',
      password: 'JudgeDemo!Password2026',
      full_name: 'Competition Judge (Demo)',
    })
    mockLogin.mockResolvedValue({
      id: 99,
      email: 'judge-demo@briefready.test',
      full_name: 'Competition Judge (Demo)',
    })

    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    )

    const guestBtn = await screen.findByRole('button', { name: /Continue as Guest/i })
    expect(guestBtn).toBeTruthy()
    expect(screen.getByText('Demo')).toBeTruthy()
    expect(
      screen.getByText('Explore BriefReady without creating an account.')
    ).toBeTruthy()
    expect(screen.queryByText('judge-demo@briefready.test')).toBeNull()
    expect(screen.queryByText('JudgeDemo!Password2026')).toBeNull()

    fireEvent.click(guestBtn)
    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledTimes(1)
      expect(mockLogin).toHaveBeenCalledWith({
        email: 'judge-demo@briefready.test',
        password: 'JudgeDemo!Password2026',
        rememberMe: true,
      })
      expect(mockNavigate).toHaveBeenCalledWith('/', { replace: true })
    })
  })

  it('prevents duplicate requests on rapid clicks and shows error on failure', async () => {
    vi.spyOn(api, 'fetchDemoAccount').mockResolvedValue({
      enabled: true,
      email: 'judge-demo@briefready.test',
      password: 'JudgeDemo!Password2026',
      full_name: 'Competition Judge (Demo)',
    })

    let rejectLogin
    mockLogin.mockImplementation(
      () =>
        new Promise((_resolve, reject) => {
          rejectLogin = reject
        })
    )

    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    )

    const guestBtn = await screen.findByRole('button', { name: /Continue as Guest/i })
    fireEvent.click(guestBtn)
    fireEvent.click(guestBtn)

    await waitFor(() => {
      expect(screen.getByText(/Signing in as Guest/i)).toBeTruthy()
      expect(mockLogin).toHaveBeenCalledTimes(1)
    })

    rejectLogin({
      response: {
        status: 401,
        data: { error: 'Authentication failed', message: 'Invalid email or password.' },
      },
    })

    expect(await screen.findByText('Invalid email or password.')).toBeTruthy()
  })

  it('hides Continue as Guest button when demo account is disabled', async () => {
    vi.spyOn(api, 'fetchDemoAccount').mockResolvedValue({ enabled: false })

    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(api.fetchDemoAccount).toHaveBeenCalled()
    })
    expect(screen.queryByRole('button', { name: /Continue as Guest/i })).toBeNull()
  })

  it('keeps normal email and password login functional', async () => {
    vi.spyOn(api, 'fetchDemoAccount').mockResolvedValue({ enabled: false })
    mockLogin.mockResolvedValue({ id: 1, email: 'user@example.com' })

    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    )

    fireEvent.change(screen.getByLabelText(/Email Address/i), {
      target: { value: 'user@example.com' },
    })
    fireEvent.change(screen.getByLabelText(/^Password$/i), {
      target: { value: 'StrongPass!123' },
    })
    fireEvent.click(screen.getByRole('button', { name: /Sign In/i }))

    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith({
        email: 'user@example.com',
        password: 'StrongPass!123',
        rememberMe: true,
      })
      expect(mockNavigate).toHaveBeenCalledWith('/', { replace: true })
    })
  })
})
