import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  Check,
  CheckCircle2,
  CheckSquare,
  Crown,
  Eraser,
  FilePlus2,
  FileText,
  HelpCircle,
  Loader2,
  Scale,
  Settings2,
  Sparkles,
  UploadCloud,
  Zap,
} from 'lucide-react'
import ErrorAlert from '../components/ErrorAlert'
import PageBanner from '../components/PageBanner'
import { useAnalysis } from '../hooks/useAnalysis'
import { analyzeClientRequest, extractDocumentText, formatApiError } from '../services/api'
import { SAMPLE_REQUESTS } from '../utils/sampleRequests'

const MIN_CHARS = 15
const MAX_CHARS = 20000

const ANALYSIS_OPTIONS = [
  {
    id: 'quick',
    title: 'Quick Analysis',
    desc: 'Fast results for simple requests',
    badge: '~ 30s',
    icon: Zap,
    iconColor: 'text-sky-500',
  },
  {
    id: 'standard',
    title: 'Standard Analysis',
    desc: 'Detailed analysis (recommended)',
    badge: '~ 1 min',
    icon: Scale,
    iconColor: 'text-indigo-600',
  },
  {
    id: 'deep',
    title: 'Deep Analysis',
    desc: 'In-depth insights for complex projects',
    badge: '~ 2 min',
    icon: Crown,
    iconColor: 'text-amber-500',
  },
]

const WHAT_YOULL_GET = [
  {
    icon: CheckCircle2,
    title: 'Requirement Breakdown',
    desc: 'Confirmed, unclear and missing details',
  },
  {
    icon: FileText,
    title: 'Project Brief',
    desc: 'Structured summary of your project',
  },
  {
    icon: CheckSquare,
    title: 'Deliverables Checklist',
    desc: 'Complete list of expected deliverables',
  },
  {
    icon: HelpCircle,
    title: 'Clarification Questions',
    desc: 'Smart questions for missing details',
  },
]

export default function NewAnalysisPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const fileInputRef = useRef(null)
  const isSubmittingRef = useRef(false)
  const { setNewAnalysis, uiSettings } = useAnalysis()

  const [inputMode, setInputMode] = useState('paste')
  const [analysisType, setAnalysisType] = useState(
    uiSettings.defaultAnalysisType || 'standard'
  )
  const [requestText, setRequestText] = useState('')
  const [uploadedFileMeta, setUploadedFileMeta] = useState(null)
  const [isDragging, setIsDragging] = useState(false)
  const [isExtracting, setIsExtracting] = useState(false)
  const [validationError, setValidationError] = useState('')
  const [apiError, setApiError] = useState(null)
  const [isLoading, setIsLoading] = useState(false)

  useEffect(() => {
    if (location.state?.prefillText) {
      setRequestText(location.state.prefillText)
      setInputMode('paste')
      setValidationError('')
      setApiError(null)
    }
  }, [location.state])

  const trimmedLength = requestText.trim().length

  const validateInput = () => {
    if (!trimmedLength) {
      return 'Please paste a client project request before analysing.'
    }
    if (trimmedLength < MIN_CHARS) {
      return `Client request is too short (${trimmedLength}/${MIN_CHARS} minimum characters). Please provide a bit more context.`
    }
    if (trimmedLength > MAX_CHARS) {
      return `Client request exceeds the ${MAX_CHARS.toLocaleString()} character limit.`
    }
    return ''
  }

  const runAnalysis = async () => {
    if (isSubmittingRef.current || isLoading || isExtracting) {
      return
    }
    setApiError(null)

    const err = validateInput()
    if (err) {
      setValidationError(err)
      return
    }

    isSubmittingRef.current = true
    setValidationError('')
    setIsLoading(true)

    try {
      const result = await analyzeClientRequest(requestText.trim(), analysisType)
      await setNewAnalysis(requestText.trim(), result, analysisType)
      navigate('/results')
    } catch (error) {
      setApiError(formatApiError(error))
    } finally {
      isSubmittingRef.current = false
      setIsLoading(false)
    }
  }

  const handleAnalyze = async (e) => {
    e.preventDefault()
    await runAnalysis()
  }

  const handleClear = () => {
    setRequestText('')
    setUploadedFileMeta(null)
    setValidationError('')
    setApiError(null)
  }

  const handleRemoveUploadedFile = () => {
    setUploadedFileMeta(null)
    setRequestText('')
    setValidationError('')
    setApiError(null)
  }

  const formatFileSize = (bytes) => {
    if (!bytes && bytes !== 0) return ''
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
  }

  const ALLOWED_EXTENSIONS = ['.pdf', '.docx', '.txt', '.md']
  const DOCUMENT_EXTENSIONS = ['.pdf', '.docx']
  const ALLOWED_MIME_TYPES = new Set([
    '',
    'application/pdf',
    'application/x-pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/zip',
    'application/x-zip-compressed',
    'application/octet-stream',
    'text/plain',
    'text/markdown',
    'text/x-markdown',
  ])

  const containsBinaryData = (bytes, decodedText) => {
    const sampleLen = Math.min(bytes.length, 4096)
    let controlCount = 0
    for (let i = 0; i < sampleLen; i++) {
      const b = bytes[i]
      if (b === 0) return true
      if (b < 32 && b !== 9 && b !== 10 && b !== 13) {
        controlCount += 1
      }
    }
    if (sampleLen > 0 && controlCount / sampleLen > 0.02) return true
    if (decodedText.includes('\uFFFD')) return true
    return false
  }

  const processSelectedFile = async (file) => {
    if (!file) return

    const lowerName = file.name.toLowerCase()
    const hasValidExt = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext))
    const hasValidMime = ALLOWED_MIME_TYPES.has((file.type || '').toLowerCase())

    if (!hasValidExt || !hasValidMime) {
      setValidationError(
        `Unsupported file "${file.name}". Please upload a .pdf, .docx, .txt, or .md file.`
      )
      return
    }

    if (file.size === 0) {
      setValidationError(
        `The file "${file.name}" is empty. Please choose a file containing client requirements.`
      )
      return
    }

    const isDocument = DOCUMENT_EXTENSIONS.some((ext) => lowerName.endsWith(ext))
    if (isDocument) {
      if (file.size > 5 * 1024 * 1024) {
        setValidationError(
          'Document is too large. Please upload a .pdf or .docx file under 5 MB.'
        )
        return
      }
      setValidationError('')
      setApiError(null)
      setIsExtracting(true)
      setUploadedFileMeta({
        name: file.name,
        type: lowerName.endsWith('.pdf') ? 'PDF' : 'DOCX',
        size: file.size,
        status: 'extracting',
      })
      try {
        const res = await extractDocumentText(file)
        setRequestText(res.extracted_text || '')
        setUploadedFileMeta({
          name: res.filename || file.name,
          type: (res.file_type || (lowerName.endsWith('.pdf') ? 'pdf' : 'docx')).toUpperCase(),
          size: res.file_size || file.size,
          status: res.truncated ? 'truncated' : 'extracted',
          characterCount: res.character_count,
        })
      } catch (err) {
        setUploadedFileMeta({
          name: file.name,
          type: lowerName.endsWith('.pdf') ? 'PDF' : 'DOCX',
          size: file.size,
          status: 'error',
        })
        setApiError(formatApiError(err))
      } finally {
        setIsExtracting(false)
      }
      return
    }

    if (file.size > 100 * 1024) {
      setValidationError(
        'Text file is too large. Please upload a .txt or .md file under 100 KB.'
      )
      return
    }

    const reader = new FileReader()
    reader.onerror = () => {
      setValidationError(
        `Unable to read "${file.name}". Please ensure it is a readable UTF-8 text file.`
      )
    }
    reader.onload = () => {
      try {
        const buffer = reader.result
        if (!(buffer instanceof ArrayBuffer)) {
          setValidationError(`Unable to read "${file.name}".`)
          return
        }
        const bytes = new Uint8Array(buffer)
        let content = ''
        try {
          content = new TextDecoder('utf-8', { fatal: true }).decode(bytes)
        } catch {
          setValidationError(
            `The file "${file.name}" contains non-UTF-8 or binary data and cannot be imported.`
          )
          return
        }

        if (containsBinaryData(bytes, content)) {
          setValidationError(
            `The file "${file.name}" appears to contain binary or control characters and was rejected.`
          )
          return
        }

        if (!content.trim()) {
          setValidationError(
            `The file "${file.name}" is empty. Please choose a file containing client requirements.`
          )
          return
        }

        if (content.length > MAX_CHARS) {
          setValidationError(
            `The file "${file.name}" has ${content.length.toLocaleString()} characters, exceeding the ${MAX_CHARS.toLocaleString()} character limit. Please shorten it before uploading.`
          )
          return
        }

        setRequestText(content)
        setUploadedFileMeta({
          name: file.name,
          type: lowerName.endsWith('.md') ? 'MD' : 'TXT',
          size: file.size,
          status: 'extracted',
          characterCount: content.length,
        })
        setValidationError('')
        setApiError(null)
      } catch {
        setValidationError(`Unable to process "${file.name}".`)
      }
    }
    reader.readAsArrayBuffer(file)
  }

  const handleFileChange = (e) => {
    const inputEl = e.target
    const file = inputEl.files?.[0]
    inputEl.value = ''
    processSelectedFile(file)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragging(false)
    if (isLoading || isExtracting) return
    const file = e.dataTransfer?.files?.[0]
    processSelectedFile(file)
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageBanner
        icon={FilePlus2}
        title="New Analysis"
        subtitle="Paste your client requirements or upload a text file to get started."
      />

      {/* Mode Switcher + Sample Pills */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="inline-flex rounded-xl bg-white p-1 shadow-xs border border-slate-200/70">
          <button
            type="button"
            onClick={() => setInputMode('paste')}
            className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-all ${
              inputMode === 'paste'
                ? 'bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <FileText className="h-4 w-4" />
            Paste Text
          </button>
          <button
            type="button"
            onClick={() => setInputMode('upload')}
            className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-all ${
              inputMode === 'upload'
                ? 'bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <UploadCloud className="h-4 w-4" />
            Upload File
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-slate-500">Examples:</span>
          {SAMPLE_REQUESTS.map((sample) => (
            <button
              key={sample.id}
              type="button"
              disabled={isLoading}
              onClick={() => {
                setRequestText(sample.text)
                setInputMode('paste')
                setValidationError('')
                setApiError(null)
              }}
              className="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-xs transition-colors hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700 disabled:opacity-50"
            >
              {sample.title}
            </button>
          ))}
        </div>
      </div>

      {apiError && (
        <ErrorAlert
          title={apiError.title}
          message={apiError.message}
          details={apiError.details}
          onRetry={runAnalysis}
          retryDisabled={isLoading || isExtracting}
        />
      )}

      <form onSubmit={handleAnalyze} className="grid gap-6 lg:grid-cols-12">
        {/* Left Main Card */}
        <div className="card space-y-5 p-6 lg:col-span-8">
          <div className="flex items-center justify-between">
            <div>
              <label
                htmlFor="client-request-input"
                className="flex items-center gap-2 text-base font-semibold text-slate-900"
              >
                <span className="flex h-6 w-6 items-center justify-center rounded-md bg-brand-600 text-white">
                  <FileText className="h-3.5 w-3.5" />
                </span>
                Client Message
              </label>
              <p className="mt-1 text-xs text-slate-500">
                Paste the complete client message, requirements, or project idea below...
              </p>
            </div>
            <button
              type="button"
              onClick={handleClear}
              disabled={isLoading || !requestText}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-40"
            >
              <Eraser className="h-3.5 w-3.5" />
              Clear
            </button>
          </div>

          {inputMode === 'upload' && (
            <div
              onDragOver={(e) => {
                e.preventDefault()
                if (!isLoading && !isExtracting) setIsDragging(true)
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={handleDrop}
              className={`rounded-xl border-2 border-dashed p-5 text-center transition-colors ${
                isDragging
                  ? 'border-brand-500 bg-brand-100/60'
                  : 'border-brand-200 bg-brand-50/40'
              }`}
            >
              {isExtracting ? (
                <Loader2 className="mx-auto h-8 w-8 animate-spin text-brand-600" />
              ) : (
                <UploadCloud className="mx-auto h-8 w-8 text-brand-600" />
              )}
              <p className="mt-2 text-sm font-medium text-slate-800">
                {isExtracting
                  ? `Extracting text from ${uploadedFileMeta?.name || 'document'}...`
                  : 'Drag & drop a PDF or DOCX requirement document here'}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Supports .pdf and .docx (up to 5 MB), plus .txt and .md. You can review and edit extracted text below before analyzing.
              </p>
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx,.txt,.md,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain,text/markdown"
                onChange={handleFileChange}
                className="sr-only"
              />
              <div className="mt-3 flex flex-wrap items-center justify-center gap-2">
                <button
                  type="button"
                  disabled={isLoading || isExtracting}
                  onClick={() => fileInputRef.current?.click()}
                  className="btn-secondary py-1.5 text-xs disabled:opacity-50"
                >
                  {uploadedFileMeta ? 'Replace File' : 'Browse Files'}
                </button>
                {uploadedFileMeta && (
                  <button
                    type="button"
                    disabled={isLoading || isExtracting}
                    onClick={handleRemoveUploadedFile}
                    className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-white px-3 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-50 disabled:opacity-50"
                  >
                    Remove File
                  </button>
                )}
              </div>

              {uploadedFileMeta && (
                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-left text-xs">
                  <div className="flex items-center gap-2.5">
                    <span className="rounded-md bg-brand-100 px-2 py-0.5 font-semibold text-brand-800">
                      {uploadedFileMeta.type}
                    </span>
                    <span className="font-medium text-slate-800">{uploadedFileMeta.name}</span>
                    <span className="text-slate-400">
                      ({formatFileSize(uploadedFileMeta.size)})
                    </span>
                  </div>
                  <span
                    className={`font-semibold ${
                      uploadedFileMeta.status === 'error'
                        ? 'text-rose-600'
                        : uploadedFileMeta.status === 'truncated'
                          ? 'text-amber-600'
                          : 'text-emerald-600'
                    }`}
                  >
                    {uploadedFileMeta.status === 'extracting' && 'Extracting...'}
                    {uploadedFileMeta.status === 'extracted' &&
                      `Extracted (${(uploadedFileMeta.characterCount || 0).toLocaleString()} chars)`}
                    {uploadedFileMeta.status === 'truncated' &&
                      'Extracted (truncated to 20,000 chars)'}
                    {uploadedFileMeta.status === 'error' && 'Extraction failed'}
                  </span>
                </div>
              )}
            </div>
          )}

          <div className="relative">
            <textarea
              id="client-request-input"
              rows={9}
              maxLength={MAX_CHARS}
              value={requestText}
              disabled={isLoading}
              onPaste={(e) => {
                const pasted = e.clipboardData?.getData('text') || ''
                if (!pasted) return
                const el = e.currentTarget
                const selLen = (el.selectionEnd || 0) - (el.selectionStart || 0)
                const nextLen = requestText.length - selLen + pasted.length
                if (nextLen > MAX_CHARS) {
                  e.preventDefault()
                  setValidationError(
                    `Paste blocked: adding this text (${nextLen.toLocaleString()} chars) would exceed the ${MAX_CHARS.toLocaleString()} character limit.`
                  )
                }
              }}
              onChange={(e) => {
                const nextVal = e.target.value
                if (nextVal.length > MAX_CHARS) {
                  setValidationError(
                    `Client request exceeds the ${MAX_CHARS.toLocaleString()} character limit.`
                  )
                  return
                }
                setRequestText(nextVal)
                if (validationError) setValidationError('')
              }}
              placeholder="Example: We need a web application for our college library with features like book search, user registration, and online reservations..."
              className="w-full rounded-xl border border-slate-200 bg-white p-4 pb-9 text-sm leading-relaxed text-slate-900 placeholder:italic placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20 disabled:bg-slate-50"
            />
            <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-xs tabular-nums">
              <span
                className={
                  MAX_CHARS - requestText.length <= 1000
                    ? 'font-medium text-amber-600'
                    : 'text-slate-400'
                }
              >
                {MAX_CHARS - requestText.length === 0
                  ? 'Maximum character limit reached'
                  : MAX_CHARS - requestText.length <= 1000
                    ? `Approaching limit — ${(MAX_CHARS - requestText.length).toLocaleString()} characters remaining`
                    : `${(MAX_CHARS - requestText.length).toLocaleString()} characters remaining`}
              </span>
              <span
                className={
                  requestText.length >= MAX_CHARS
                    ? 'font-semibold text-rose-600'
                    : MAX_CHARS - requestText.length <= 1000
                      ? 'font-semibold text-amber-600'
                      : 'text-slate-400'
                }
              >
                {requestText.length.toLocaleString()} / {MAX_CHARS.toLocaleString()}
              </span>
            </div>
          </div>

          {validationError && (
            <p className="text-sm font-medium text-rose-600">{validationError}</p>
          )}

          {/* Analysis Options */}
          <div>
            <p className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
              <Settings2 className="h-4 w-4 text-brand-600" />
              Analysis Options
            </p>
            <div className="grid gap-3 sm:grid-cols-3">
              {ANALYSIS_OPTIONS.map((opt) => {
                const Icon = opt.icon
                const selected = analysisType === opt.id
                return (
                  <button
                    key={opt.id}
                    type="button"
                    disabled={isLoading}
                    onClick={() => setAnalysisType(opt.id)}
                    className={`relative rounded-xl border p-3.5 text-left transition-all ${
                      selected
                        ? 'border-brand-500 bg-brand-50/40 ring-1 ring-brand-500'
                        : 'border-slate-200 bg-white hover:border-brand-200'
                    }`}
                  >
                    {selected && (
                      <span className="absolute right-2.5 top-2.5 flex h-5 w-5 items-center justify-center rounded-full bg-brand-600 text-white">
                        <Check className="h-3 w-3" />
                      </span>
                    )}
                    <Icon className={`h-5 w-5 ${opt.iconColor}`} />
                    <p className="mt-2 text-sm font-semibold text-slate-900">
                      {opt.title}
                    </p>
                    <p className="mt-0.5 text-[11px] text-slate-500">{opt.desc}</p>
                    <span className="mt-2 inline-block rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600">
                      {opt.badge}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>
        </div>

        {/* Right Column: What You'll Get + Start Analysis */}
        <div className="space-y-4 lg:col-span-4">
          <div className="card p-6">
            <h2 className="text-base font-bold text-slate-900">What You&apos;ll Get</h2>
            <div className="mt-4 space-y-4">
              {WHAT_YOULL_GET.map(({ icon: Icon, title, desc }) => (
                <div key={title} className="flex items-start gap-3">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-100 text-brand-700">
                    <Icon className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-slate-900">{title}</p>
                    <p className="text-xs text-slate-500">{desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <button
            type="submit"
            disabled={isLoading || isExtracting}
            className="btn-primary w-full py-3.5 text-base shadow-md shadow-purple-700/20 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isLoading ? (
              <>
                <Loader2 className="h-5 w-5 animate-spin" />
                Running {analysisType === 'quick' ? 'Quick' : analysisType === 'deep' ? 'Deep' : 'Standard'} Analysis...
              </>
            ) : (
              <>
                <Sparkles className="h-5 w-5" />
                Start Analysis
                <ArrowRight className="h-4 w-4" />
              </>
            )}
          </button>
          <p className="text-center text-xs text-slate-500">
            Takes just a few moments · Evidence verified on backend
          </p>
        </div>
      </form>
    </div>
  )
}
