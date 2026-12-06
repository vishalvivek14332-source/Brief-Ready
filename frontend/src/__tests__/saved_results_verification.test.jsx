import '@testing-library/jest-dom/vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import AnalysisResultsPage from '../pages/AnalysisResultsPage'
import ClarificationQuestionsPage from '../pages/ClarificationQuestionsPage'
import DeliverablesPage from '../pages/DeliverablesPage'
import MyAnalysesPage from '../pages/MyAnalysesPage'
import savedRecords from './fixtures/saved_food_records.json'

const mockUseAnalysis = vi.fn()
const mockSelectAnalysis = vi.fn()

vi.mock('../hooks/useAnalysis', () => ({
  useAnalysis: () => mockUseAnalysis(),
}))

function renderWithAnalysis(record, ui) {
  mockUseAnalysis.mockReturnValue({
    activeRecord: record,
    recentRecords: [savedRecords.standard, savedRecords.deep],
    totalRecords: 2,
    hasMoreRecords: false,
    analysesLoading: false,
    loadingMore: false,
    syncError: null,
    deliverableChecks: {},
    questionStates: {},
    selectRecentAnalysis: mockSelectAnalysis,
    loadMoreAnalyses: vi.fn(),
    toggleDeliverable: vi.fn(),
    toggleQuestionAnswered: vi.fn(),
    updateQuestionAnswer: vi.fn(),
    deleteSingleAnalysis: vi.fn(),
    clearAllHistory: vi.fn(),
  })
  return render(<MemoryRouter>{ui}</MemoryRouter>)
}

describe('Saved Standard and Deep Mode Results Page Verification', () => {
  let consoleErrorSpy

  beforeEach(() => {
    consoleErrorSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
    mockSelectAnalysis.mockReset()
  })

  afterEach(() => {
    consoleErrorSpy.mockRestore()
    cleanup()
  })

  it.each([
    ['standard', savedRecords.standard, 24, 1, 2, 6, 24, 3],
    ['deep', savedRecords.deep, 33, 1, 2, 6, 27, 3],
  ])(
    'renders %s mode Results, Deliverables, Clarification Questions, and History without errors',
    (
      _mode,
      record,
      expectedConfirmed,
      expectedUnclear,
      expectedMissing,
      expectedVague,
      expectedDeliverables,
      expectedQuestions
    ) => {
      const { container } = renderWithAnalysis(record, <AnalysisResultsPage />)

      expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
        record.analysis.project_title
      )

      // Confirmed tab (default)
      expect(record.analysis.confirmed_requirements).toHaveLength(expectedConfirmed)
      for (const req of record.analysis.confirmed_requirements) {
        expect(container.textContent).toContain(req.requirement)
        expect(container.textContent).toContain(req.evidence)
      }

      // Unclear & Vague Terms tab (Vague-Language Warnings section is always visible below tabs)
      const unclearButtons = screen.getAllByRole('button', { name: /Unclear/i })
      fireEvent.click(unclearButtons[unclearButtons.length - 1])
      expect(record.analysis.unclear_requirements).toHaveLength(expectedUnclear)
      for (const u of record.analysis.unclear_requirements) {
        expect(container.textContent).toContain(u.requirement)
        expect(container.textContent).toContain(u.evidence)
      }
      expect(record.analysis.vague_terms).toHaveLength(expectedVague)
      for (const vt of record.analysis.vague_terms) {
        expect(container.textContent).toContain(vt.term)
        expect(container.textContent).toContain(vt.evidence)
      }

      // Missing tab
      const missingButtons = screen.getAllByRole('button', { name: /Missing/i })
      fireEvent.click(missingButtons[missingButtons.length - 1])
      expect(record.analysis.missing_requirements).toHaveLength(expectedMissing)
      for (const m of record.analysis.missing_requirements) {
        expect(container.textContent).toContain(m.field)
        expect(container.textContent).toContain(m.reason)
      }

      // Overview tab
      fireEvent.click(screen.getByRole('button', { name: /^Overview$/i }))
      expect(container.textContent).toContain(record.analysis.project_overview)

      cleanup()

      // Deliverables page
      const delivView = renderWithAnalysis(record, <DeliverablesPage />)
      expect(record.analysis.deliverables).toHaveLength(expectedDeliverables)
      for (const d of record.analysis.deliverables) {
        expect(delivView.container.textContent).toContain(d.item)
      }

      cleanup()

      // Clarification Questions page
      const qView = renderWithAnalysis(record, <ClarificationQuestionsPage />)
      expect(record.analysis.clarification_questions).toHaveLength(expectedQuestions)
      for (const q of record.analysis.clarification_questions) {
        expect(qView.container.textContent).toContain(q.question)
      }

      expect(consoleErrorSpy).not.toHaveBeenCalled()
    }
  )

  it('displays both saved Standard and Deep analyses in Analysis History and opens them', () => {
    renderWithAnalysis(savedRecords.deep, <MyAnalysesPage />)

    const historyButtons = screen.getAllByRole('button', {
      name: /Online Food Ordering and Restaurant Management System/i,
    })
    expect(historyButtons.length).toBeGreaterThanOrEqual(2)
    fireEvent.click(historyButtons[0])
    expect(mockSelectAnalysis).toHaveBeenCalled()
    expect(consoleErrorSpy).not.toHaveBeenCalled()
  })

  it('renders multiple evidence_items separately and completely on Results page', () => {
    const multiEvidenceRecord = {
      ...savedRecords.deep,
      analysis: {
        ...savedRecords.deep.analysis,
        confirmed_requirements: [
          {
            requirement: 'PostgreSQL in production with SQLite locally',
            evidence:
              'The backend must use "PostgreSQL" in production | with SQLite for local dev.',
            evidence_items: [
              'The backend must use "PostgreSQL" in production',
              'with SQLite for local dev.',
            ],
            category: 'technical',
            explanation: 'Explicit database configuration.',
          },
        ],
      },
    }

    const { container } = renderWithAnalysis(
      multiEvidenceRecord,
      <AnalysisResultsPage />
    )
    const listItems = container.querySelectorAll('ul li')
    const texts = Array.from(listItems).map((li) => li.textContent)
    expect(
      texts.some((t) =>
        t.includes('The backend must use "PostgreSQL" in production')
      )
    ).toBe(true)
    expect(texts.some((t) => t.includes('with SQLite for local dev.'))).toBe(
      true
    )
    expect(consoleErrorSpy).not.toHaveBeenCalled()
  })
})
