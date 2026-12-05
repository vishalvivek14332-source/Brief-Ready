import '@testing-library/jest-dom/vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import TopBar from '../components/TopBar'
import AnalysisResultsPage from '../pages/AnalysisResultsPage'
import ClarificationQuestionsPage from '../pages/ClarificationQuestionsPage'
import DeliverablesPage from '../pages/DeliverablesPage'
import ProjectBriefPage from '../pages/ProjectBriefPage'
import { buildNotifications } from '../utils/notifications'

const mockUseAnalysis = vi.fn()
const mockUseAuth = vi.fn()

vi.mock('../hooks/useAnalysis', () => ({
  useAnalysis: () => mockUseAnalysis(),
}))

vi.mock('../hooks/useAuth', () => ({
  useAuth: () => mockUseAuth(),
}))

const SAMPLE_RECORD = {
  id: 'rec-1',
  createdAt: '2026-12-05T10:00:00.000Z',
  analysisType: 'standard',
  sourceText: 'Build a bakery site with Stripe checkout.',
  analysis: {
    project_title: 'Bakery App',
    project_overview: 'Ordering app for a bakery.',
    confirmed_requirements: [
      {
        requirement: 'Stripe checkout',
        evidence: 'Stripe checkout',
        category: 'functional',
        explanation: 'Explicitly stated.',
      },
    ],
    unclear_requirements: [
      {
        requirement: 'Menu management',
        evidence: 'bakery site',
        ambiguity: 'Admin flow unclear.',
        clarification_needed: 'Specify admin flow.',
      },
    ],
    missing_requirements: [],
    vague_terms: [{ term: 'fast', evidence: 'fast', why_vague: 'No SLA.' }],
    contradictions: [],
    deliverables: [{ item: 'Stripe integration', source_requirement: 'Stripe checkout' }],
    clarification_questions: [
      {
        question: 'How should the menu be updated?',
        priority: 'high',
        reason: 'Needed for admin scope.',
        related_requirement: 'Menu management',
      },
    ],
    project_brief: {
      project_overview: 'Ordering app for a bakery.',
      confirmed_objectives: ['Stripe checkout'],
      target_users: 'Customers',
      confirmed_functional_requirements: ['Stripe checkout'],
      confirmed_non_functional_requirements: ['To be confirmed'],
      scope_and_deliverables: ['Stripe integration'],
      unclear_details: [],
      missing_information: [],
      assumptions_requiring_confirmation: ['How should the menu be updated?'],
    },
  },
  editedBrief: null,
  deliverables: [
    { id: 'del-0', item: 'Stripe integration', source_requirement: 'Stripe checkout', status: 'pending' },
  ],
  questionStates: {},
}

describe('BR-006: Empty-state and populated heading semantics', () => {
  beforeEach(() => {
    mockUseAuth.mockReturnValue({
      user: { id: 1, full_name: 'Test User', email: 'test@example.com' },
      logout: vi.fn(),
    })
  })

  afterEach(() => {
    cleanup()
    vi.clearAllMocks()
  })

  it.each([
    ['Analysis Results', AnalysisResultsPage],
    ['Project Brief', ProjectBriefPage],
    ['Deliverables Checklist', DeliverablesPage],
    ['Clarification Questions', ClarificationQuestionsPage],
  ])('empty %s page renders exactly one <h1>', (expectedHeading, PageComponent) => {
    mockUseAnalysis.mockReturnValue({
      activeRecord: null,
      updateEditedBrief: vi.fn(),
      toggleDeliverableStatus: vi.fn(),
      updateQuestionState: vi.fn(),
    })

    const { container } = render(
      <MemoryRouter>
        <PageComponent />
      </MemoryRouter>
    )
    const h1s = container.querySelectorAll('h1')
    expect(h1s).toHaveLength(1)
    expect(h1s[0]).toHaveTextContent(expectedHeading)
  })

  it.each([
    ['Bakery App', AnalysisResultsPage],
    ['Project Brief', ProjectBriefPage],
    ['Deliverables Checklist', DeliverablesPage],
    ['Clarification Questions', ClarificationQuestionsPage],
  ])('populated %s page has exactly one <h1> without duplicates', (expectedHeading, PageComponent) => {
    mockUseAnalysis.mockReturnValue({
      activeRecord: SAMPLE_RECORD,
      updateEditedBrief: vi.fn(),
      toggleDeliverableStatus: vi.fn(),
      updateQuestionState: vi.fn(),
    })

    const { container } = render(
      <MemoryRouter>
        <PageComponent />
      </MemoryRouter>
    )
    const h1s = container.querySelectorAll('h1')
    expect(h1s).toHaveLength(1)
    expect(h1s[0]).toHaveTextContent(expectedHeading)
  })
})

describe('BR-007: Notification filtering, read/dismiss, and TopBar integration', () => {
  afterEach(() => {
    cleanup()
    vi.clearAllMocks()
  })

  it('filters categories based on uiSettings and computes unread counts accurately', () => {
    const allEnabled = buildNotifications(
      [SAMPLE_RECORD],
      {
        notifyComplete: true,
        notifyWarnings: true,
        notifyDeliverables: true,
        notifyQuestions: true,
      },
      { readIds: [], dismissedIds: [] }
    )
    expect(allEnabled.notifications).toHaveLength(4)
    expect(allEnabled.unreadCount).toBe(4)

    const warningsDisabled = buildNotifications(
      [SAMPLE_RECORD],
      {
        notifyComplete: true,
        notifyWarnings: false,
        notifyDeliverables: true,
        notifyQuestions: false,
      },
      { readIds: ['complete:rec-1'], dismissedIds: ['deliverables:rec-1'] }
    )
    expect(warningsDisabled.notifications).toHaveLength(1)
    expect(warningsDisabled.notifications[0].id).toBe('complete:rec-1')
    expect(warningsDisabled.unreadCount).toBe(0)
  })

  it('TopBar renders unread badge, mark-as-read, and dismiss actions', () => {
    const markNotificationRead = vi.fn()
    const markAllNotificationsRead = vi.fn()
    const dismissNotification = vi.fn()

    mockUseAuth.mockReturnValue({
      user: { id: 1, full_name: 'Test User', email: 'test@example.com' },
      logout: vi.fn(),
    })
    mockUseAnalysis.mockReturnValue({
      recentRecords: [SAMPLE_RECORD],
      selectRecentAnalysis: vi.fn(),
      notifications: [
        {
          id: 'complete:rec-1',
          category: 'complete',
          record: SAMPLE_RECORD,
          route: '/results',
          title: 'Analysis completed: Bakery App',
          detail: '1 confirmed · 1 unclear',
          read: false,
        },
      ],
      unreadNotificationCount: 1,
      markNotificationRead,
      markAllNotificationsRead,
      dismissNotification,
    })

    render(
      <MemoryRouter>
        <TopBar onOpenMobileNav={vi.fn()} />
      </MemoryRouter>
    )

    expect(screen.getByTestId('notif-badge')).toHaveTextContent('1')
    fireEvent.click(screen.getByRole('button', { name: 'Notifications' }))
    expect(screen.getByText('Analysis completed: Bakery App')).toBeInTheDocument()

    fireEvent.click(
      screen.getByRole('button', { name: 'Mark Analysis completed: Bakery App as read' })
    )
    expect(markNotificationRead).toHaveBeenCalledWith('complete:rec-1')

    fireEvent.click(
      screen.getByRole('button', { name: 'Dismiss Analysis completed: Bakery App' })
    )
    expect(dismissNotification).toHaveBeenCalledWith('complete:rec-1')
  })
})
