import '@testing-library/jest-dom/vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import AnalysisResultsPage from '../pages/AnalysisResultsPage'
import NewAnalysisPage from '../pages/NewAnalysisPage'
import ProjectBriefPage from '../pages/ProjectBriefPage'

const mockUseAnalysis = vi.fn()
const mockExtractDocumentText = vi.fn()
const mockExportProjectBrief = vi.fn()
const mockAnalyzeClientRequest = vi.fn()

vi.mock('../hooks/useAnalysis', () => ({
  useAnalysis: () => mockUseAnalysis(),
}))

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal()
  return {
    ...actual,
    analyzeClientRequest: (...args) => mockAnalyzeClientRequest(...args),
    extractDocumentText: (...args) => mockExtractDocumentText(...args),
    exportProjectBrief: (...args) => mockExportProjectBrief(...args),
  }
})

const CONFLICT_RECORD = {
  id: 'rec-r3',
  createdAt: '2026-12-11T10:00:00.000Z',
  analysisType: 'deep',
  sourceText: 'Mobile app vs desktop browser only.',
  conflictStates: {},
  deliverables: [],
  questionStates: {},
  analysis: {
    project_title: 'Field Portal',
    project_overview: 'Field operations portal.',
    confirmed_requirements: [],
    unclear_requirements: [],
    missing_requirements: [],
    vague_terms: [],
    contradictions: [
      {
        title: 'Mobile App vs. Desktop-Browser Exclusivity',
        category: 'platform',
        conflicting_requirements: [
          { requirement: 'Mobile app', evidence: 'Mobile app' },
          { requirement: 'Desktop browser only', evidence: 'desktop browser only' },
        ],
        evidence: ['Mobile app', 'desktop browser only'],
        explanation: 'A native mobile app cannot run exclusively in desktop browsers.',
        severity: 'high',
        clarification_question: 'Should we build a mobile app or desktop web app?',
        status: 'unresolved',
        is_duplicate: true,
      },
    ],
    deliverables: [],
    clarification_questions: [],
    project_brief: {
      project_overview: 'Field operations portal.',
      target_users: 'Field staff',
      confirmed_objectives: [],
      confirmed_functional_requirements: [],
      confirmed_non_functional_requirements: [],
      scope_and_deliverables: [],
      unclear_details: [],
      missing_information: [],
      assumptions_requiring_confirmation: [],
    },
  },
}

describe('Round 3 Features UI Integration', () => {
  beforeEach(() => {
    mockAnalyzeClientRequest.mockReset()
    mockExtractDocumentText.mockReset()
    mockExportProjectBrief.mockReset()
  })

  afterEach(() => {
    cleanup()
  })

  it('uploads PDF in NewAnalysisPage, extracts text, displays metadata, and supports removal', async () => {
    mockUseAnalysis.mockReturnValue({
      setNewAnalysis: vi.fn(),
      uiSettings: { defaultAnalysisType: 'standard' },
    })
    mockExtractDocumentText.mockResolvedValue({
      filename: 'client-spec.pdf',
      file_type: 'pdf',
      file_size: 2048,
      character_count: 52,
      extracted_text: 'Build a customer portal with PostgreSQL and Render.',
      truncated: false,
    })

    render(
      <MemoryRouter>
        <NewAnalysisPage />
      </MemoryRouter>
    )

    fireEvent.click(screen.getByRole('button', { name: /Upload File/i }))
    expect(
      screen.getByText(/Drag & drop a PDF or DOCX requirement document here/i)
    ).toBeInTheDocument()

    const fileInput = document.querySelector('input[type="file"]')
    const file = new File(['%PDF-1.4 test'], 'client-spec.pdf', {
      type: 'application/pdf',
    })
    fireEvent.change(fileInput, { target: { files: [file] } })

    await waitFor(() => {
      expect(mockExtractDocumentText).toHaveBeenCalledWith(file)
    })
    expect(screen.getByText('client-spec.pdf')).toBeInTheDocument()
    expect(screen.getByText(/Extracted \(52 chars\)/i)).toBeInTheDocument()
    expect(screen.getByRole('textbox')).toHaveValue(
      'Build a customer portal with PostgreSQL and Render.'
    )

    fireEvent.click(screen.getByRole('button', { name: /Remove File/i }))
    expect(screen.queryByText('client-spec.pdf')).not.toBeInTheDocument()
  })

  it('displays Conflicts tab details and updates conflict resolution status', () => {
    const updateConflictStatus = vi.fn()
    mockUseAnalysis.mockReturnValue({
      activeRecord: CONFLICT_RECORD,
      updateConflictStatus,
    })

    render(
      <MemoryRouter>
        <AnalysisResultsPage />
      </MemoryRouter>
    )

    const conflictsTab = screen.getByRole('button', { name: /Conflicts/i })
    fireEvent.click(conflictsTab)

    expect(
      screen.getByText('Mobile App vs. Desktop-Browser Exclusivity')
    ).toBeInTheDocument()
    expect(screen.getByText('Duplicate / Overlap')).toBeInTheDocument()
    expect(
      screen.getByText(/A native mobile app cannot run exclusively in desktop browsers/i)
    ).toBeInTheDocument()

    const select = screen.getByLabelText(/Status:/i)
    fireEvent.change(select, { target: { value: 'resolved' } })
    expect(updateConflictStatus).toHaveBeenCalledWith('conflict-0', 'resolved')
  })

  it('previews brief and triggers PDF and DOCX export on ProjectBriefPage', async () => {
    mockUseAnalysis.mockReturnValue({
      activeRecord: CONFLICT_RECORD,
      updateEditedBrief: vi.fn(),
    })
    global.URL.createObjectURL = vi.fn(() => 'blob:mock')
    global.URL.revokeObjectURL = vi.fn()
    mockExportProjectBrief.mockResolvedValue({
      blob: new Blob(['mock']),
      filename: 'field-portal-project-brief.pdf',
    })

    render(
      <MemoryRouter>
        <ProjectBriefPage />
      </MemoryRouter>
    )

    fireEvent.change(screen.getByLabelText(/Client Name/i), {
      target: { value: 'Acme Corp' },
    })
    fireEvent.click(screen.getByRole('button', { name: /Preview Brief/i }))
    expect(screen.getByText('BriefReady Document Preview')).toBeInTheDocument()
    expect(screen.getByText(/Prepared for Acme Corp/i)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Export PDF/i }))
    await waitFor(() => {
      expect(mockExportProjectBrief).toHaveBeenCalledWith('rec-r3', {
        format: 'pdf',
        clientName: 'Acme Corp',
      })
    })

    fireEvent.click(screen.getByRole('button', { name: /Export DOCX/i }))
    await waitFor(() => {
      expect(mockExportProjectBrief).toHaveBeenCalledWith('rec-r3', {
        format: 'docx',
        clientName: 'Acme Corp',
      })
    })
  })

  it('blocks PDF/DOCX export during unsaved edits, keeps blocked on failed save, and re-enables after successful save', async () => {
    const updateEditedBrief = vi
      .fn()
      .mockResolvedValueOnce(false)
      .mockResolvedValueOnce(true)

    mockUseAnalysis.mockReturnValue({
      activeRecord: CONFLICT_RECORD,
      updateEditedBrief,
    })

    render(
      <MemoryRouter>
        <ProjectBriefPage />
      </MemoryRouter>
    )

    const exportPdfBtn = screen.getByRole('button', { name: /Export PDF/i })
    const exportDocxBtn = screen.getByRole('button', { name: /Export DOCX/i })
    expect(exportPdfBtn).not.toBeDisabled()
    expect(exportDocxBtn).not.toBeDisabled()

    // Enter edit mode without editing yet: exports remain enabled
    fireEvent.click(screen.getByRole('button', { name: /Edit Brief/i }))
    expect(exportPdfBtn).not.toBeDisabled()

    // Edit Overview field -> unsaved edits block PDF/DOCX export while .md still works
    const textareas = document.querySelectorAll('textarea')
    fireEvent.change(textareas[0], { target: { value: 'Updated overview draft.' } })
    expect(exportPdfBtn).toBeDisabled()
    expect(exportDocxBtn).toBeDisabled()
    expect(
      screen.getByText(/You have unsaved edits\. Save your changes before exporting/i)
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Download \.md/i })).not.toBeDisabled()

    // First save fails -> exports must remain blocked
    fireEvent.click(screen.getByRole('button', { name: /Save Edits/i }))
    await waitFor(() => {
      expect(updateEditedBrief).toHaveBeenCalledTimes(1)
    })
    expect(exportPdfBtn).toBeDisabled()
    expect(exportDocxBtn).toBeDisabled()
    expect(
      screen.getByText(/Failed to save changes\. Please retry before exporting\./i)
    ).toBeInTheDocument()

    // Second save succeeds -> exports re-enabled
    fireEvent.click(screen.getByRole('button', { name: /Save Edits/i }))
    await waitFor(() => {
      expect(updateEditedBrief).toHaveBeenCalledTimes(2)
    })
    await waitFor(() => {
      expect(exportPdfBtn).not.toBeDisabled()
      expect(exportDocxBtn).not.toBeDisabled()
    })
  })

  it('prevents duplicate rapid submissions, preserves uploaded file & text on 502 error, and succeeds on Retry', async () => {
    const setNewAnalysis = vi.fn().mockResolvedValue(CONFLICT_RECORD)
    mockUseAnalysis.mockReturnValue({
      setNewAnalysis,
      uiSettings: { defaultAnalysisType: 'standard' },
    })
    mockExtractDocumentText.mockResolvedValue({
      filename: 'campus.pdf',
      file_type: 'pdf',
      file_size: 4096,
      character_count: 52,
      extracted_text: 'Build a Smart Campus portal with student login.',
      truncated: false,
    })

    let rejectFirst
    mockAnalyzeClientRequest.mockImplementationOnce(
      () =>
        new Promise((_res, rej) => {
          rejectFirst = rej
        })
    )
    mockAnalyzeClientRequest.mockResolvedValueOnce(CONFLICT_RECORD.analysis)

    render(
      <MemoryRouter>
        <NewAnalysisPage />
      </MemoryRouter>
    )

    fireEvent.click(screen.getByRole('button', { name: /Upload File/i }))
    const fileInput = document.querySelector('input[type="file"]')
    const file = new File(['%PDF-1.4 campus'], 'campus.pdf', {
      type: 'application/pdf',
    })
    fireEvent.change(fileInput, { target: { files: [file] } })

    await waitFor(() => {
      expect(screen.getByText('campus.pdf')).toBeInTheDocument()
    })

    const submitBtn = screen.getByRole('button', { name: /Start Analysis/i })
    fireEvent.click(submitBtn)
    fireEvent.click(submitBtn)
    fireEvent.click(submitBtn)

    // Only one request sent despite 3 rapid clicks
    expect(mockAnalyzeClientRequest).toHaveBeenCalledTimes(1)
    expect(submitBtn).toBeDisabled()

    // Simulate upstream 502 failure
    rejectFirst({
      response: {
        status: 502,
        data: {
          error: 'AI service unavailable',
          message:
            'The Gemini AI service is temporarily busy due to high demand. Please wait a few seconds and try again.',
        },
      },
    })

    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument()
    })
    // Uploaded document metadata and extracted text remain preserved
    expect(screen.getByText('campus.pdf')).toBeInTheDocument()
    expect(screen.getByRole('textbox')).toHaveValue(
      'Build a Smart Campus portal with student login.'
    )
    expect(setNewAnalysis).not.toHaveBeenCalled()

    // Click Retry Analysis -> succeeds and saves exactly once
    fireEvent.click(screen.getByRole('button', { name: /Retry Analysis/i }))
    await waitFor(() => {
      expect(setNewAnalysis).toHaveBeenCalledTimes(1)
    })
    expect(mockAnalyzeClientRequest).toHaveBeenCalledTimes(2)
  })
})
