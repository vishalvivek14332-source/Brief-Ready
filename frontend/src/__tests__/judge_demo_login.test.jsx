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

describe('Judge Demo Account on LoginPage', () => {
  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
    mockLogin.mockReset()
    mockNavigate.mockReset()
  })

  it('displays demo credentials, copies them, and logs in with Demo Account', async () => {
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

    const writeTextMock = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText: writeTextMock },
      configurable: true,
    })

    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    )

    expect(
      await screen.findByRole('heading', { name: /Try BriefReady as a Judge/i })
    ).toBeTruthy()
    expect(screen.getByText('judge-demo@briefready.test')).toBeTruthy()
    expect(screen.getByText('JudgeDemo!Password2026')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: /Copy demo email/i }))
    await waitFor(() => {
      expect(writeTextMock).toHaveBeenCalledWith('judge-demo@briefready.test')
    })

    fireEvent.click(screen.getByRole('button', { name: /Copy demo password/i }))
    await waitFor(() => {
      expect(writeTextMock).toHaveBeenCalledWith('JudgeDemo!Password2026')
    })

    fireEvent.click(
      screen.getByRole('button', { name: /Login with Demo Account/i })
    )
    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith({
        email: 'judge-demo@briefready.test',
        password: 'JudgeDemo!Password2026',
        rememberMe: true,
      })
      expect(mockNavigate).toHaveBeenCalledWith('/', { replace: true })
    })
  })

  it('hides Judge Demo section when demo account is disabled', async () => {
    vi.spyOn(api, 'fetchDemoAccount').mockResolvedValue({ enabled: false })

    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(api.fetchDemoAccount).toHaveBeenCalled()
    })
    expect(
      screen.queryByRole('heading', { name: /Try BriefReady as a Judge/i })
    ).toBeNull()
  })
})
