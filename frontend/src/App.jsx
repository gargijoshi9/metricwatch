import { useEffect, useRef, useState } from 'react'
import {
  Activity,
  CheckCircle,
  Database,
  Eye,
  Moon,
  Server,
  Sparkles,
  Sun,
  UploadCloud,
} from 'lucide-react'
import LandingPage from './components/LandingPage'
import UploadPage from './components/UploadPage'
import ResultsDashboard from './components/ResultsDashboard'
import FileAnomalyModal from './components/FileAnomalyModal'
import {
  SAMPLE_CSV_RAW,
  analyzeData,
  parseCSV,
  mapBackendAnalysisToDashboard,
} from './utils/csvAnalyzer'
import {
  checkHealth,
  uploadDataset,
  listDatasets,
  getDatasetAnomalies,
} from './services/api'
import './App.css'

const THEME_KEY = 'metricwatch-theme'

function getInitialTheme() {
  try {
    const saved = localStorage.getItem(THEME_KEY)
    if (saved === 'light' || saved === 'dark') return saved
  } catch {
    // localStorage unavailable
  }
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export default function App() {
  const [theme, setTheme] = useState(getInitialTheme)
  const [currentPage, setCurrentPage] = useState('landing') // 'landing' | 'upload' | 'results'
  const [file, setFile] = useState(null)
  const [fileContent, setFileContent] = useState('')
  const [fileMeta, setFileMeta] = useState(null)
  const [analysisStatus, setAnalysisStatus] = useState('idle') // 'idle' | 'analyzing' | 'done'
  const [analysisProgress, setAnalysisProgress] = useState({ step: 0, percent: 0 })
  const [sensitivity, setSensitivity] = useState(2.0)
  const [analysisData, setAnalysisData] = useState(() => {
    // Pre-calculate sample business data so results are available immediately on load or demo
    try {
      const { headers, rows } = parseCSV(SAMPLE_CSV_RAW)
      return analyzeData(rows, headers, 2.0)
    } catch {
      return null
    }
  })
  const [fileName, setFileName] = useState('sample_business_data.csv')
  const [backendStatus, setBackendStatus] = useState('checking') // 'connected' | 'offline' | 'checking'
  const [uploadError, setUploadError] = useState('')
  const [historyList, setHistoryList] = useState([])

  // Modal inspection state
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [modalFocusedMetric, setModalFocusedMetric] = useState(null)

  const progressTimerRef = useRef(null)

  // Check backend connectivity on mount and load past datasets
  useEffect(() => {
    async function initBackend() {
      try {
        const health = await checkHealth()
        if (health && health.status === 'healthy') {
          setBackendStatus('connected')
          // Fetch real past datasets from PostgreSQL backend
          try {
            const datasetsRes = await listDatasets(0, 10)
            if (datasetsRes && Array.isArray(datasetsRes.items)) {
              const liveHistory = datasetsRes.items.map((d) => ({
                id: `db-${d.id}`,
                datasetId: d.id,
                file: d.filename,
                date: d.uploaded_at ? new Date(d.uploaded_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : 'Recent',
                results: [
                  {
                    metric: 'Detected Anomalies',
                    value: `${d.anomaly_count}`,
                    change: d.anomaly_count > 0 ? d.anomaly_count : 0,
                    severity: d.anomaly_count > 2 ? 'high' : d.anomaly_count > 0 ? 'medium' : 'low',
                    explanation: `Persisted in PostgreSQL (${d.row_count || 0} rows, ${d.quality_issue_count || 0} data quality alerts).`,
                  },
                ],
              }))
              setHistoryList(liveHistory)
            }
          } catch (e) {
            console.warn('Could not load historical datasets from API:', e)
          }
        } else {
          setBackendStatus('offline')
        }
      } catch {
        setBackendStatus('offline')
      }
    }
    initBackend()
  }, [])

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
    try {
      localStorage.setItem(THEME_KEY, theme)
    } catch {
      // ignore
    }
  }, [theme])

  useEffect(() => {
    return () => clearInterval(progressTimerRef.current)
  }, [])

  // Action: Load Built-in Sample Business Data
  function handleLoadSampleData() {
    try {
      const { headers, rows } = parseCSV(SAMPLE_CSV_RAW)
      const analyzed = analyzeData(rows, headers, sensitivity)
      const blob = new Blob([SAMPLE_CSV_RAW], { type: 'text/csv' })
      const sampleFile = new File([blob], 'sample_business_data.csv', { type: 'text/csv' })

      setFile(sampleFile)
      setFileContent(SAMPLE_CSV_RAW)
      setFileName('sample_business_data.csv')
      setFileMeta({
        rows: rows.length,
        columns: headers.length,
        columnList: headers,
      })
      setAnalysisData(analyzed)
      setAnalysisStatus('done')
      setCurrentPage('results')
    } catch (err) {
      console.error('Failed to load sample data:', err)
    }
  }

  // Action: User Selects File
  function handleFileSelect(selectedFile) {
    setFile(selectedFile)
    setFileName(selectedFile.name)
    setAnalysisStatus('idle')
    setUploadError('')

    const reader = new FileReader()
    reader.onload = (e) => {
      const text = e.target.result
      setFileContent(text)
      try {
        const { headers, rows } = parseCSV(text)
        setFileMeta({
          rows: rows.length,
          columns: headers.length,
          columnList: headers,
        })
      } catch (err) {
        console.error('Error parsing file preview:', err)
      }
    }
    reader.readAsText(selectedFile)
  }

  // Action: User Clears File
  function handleFileClear() {
    setFile(null)
    setFileContent('')
    setFileMeta(null)
    setAnalysisStatus('idle')
    setUploadError('')
  }

  // Action: Trigger Analysis with live FastAPI Backend
  async function handleRunAnalysis() {
    if (!fileContent && !file) {
      handleLoadSampleData()
      return
    }

    setUploadError('')
    setAnalysisStatus('analyzing')
    setAnalysisProgress({ step: 0, percent: 20 })

    const activeFile =
      file ||
      new File([new Blob([fileContent], { type: 'text/csv' })], fileName || 'uploaded.csv', {
        type: 'text/csv',
      })

    setAnalysisProgress({ step: 1, percent: 45 })

    let uploadResp
    let backendAnomalies = []

    try {
      uploadResp = await uploadDataset(activeFile)
      setBackendStatus('connected')
    } catch (uploadErr) {
      console.error('Backend dataset upload failed:', uploadErr)
      setUploadError(uploadErr?.message || 'Dataset upload failed. Please check the file and backend connection.')
      setAnalysisStatus('idle')
      setAnalysisProgress({ step: 0, percent: 0 })
      return
    }

    if (!uploadResp?.dataset?.id) {
      console.error('Invalid upload response: missing dataset.id', uploadResp)
      setUploadError('Dataset upload succeeded, but the server returned an invalid response (missing dataset ID).')
      setAnalysisStatus('idle')
      setAnalysisProgress({ step: 0, percent: 0 })
      return
    }

    setAnalysisProgress({ step: 2, percent: 75 })

    try {
      const anomResp = await getDatasetAnomalies(uploadResp.dataset.id, { limit: 100 })
      backendAnomalies = anomResp?.items || []
    } catch (fetchErr) {
      console.error('Failed to retrieve persisted anomalies after upload:', fetchErr)
      setUploadError(
        `Dataset '${uploadResp.dataset.filename || fileName}' (ID #${uploadResp.dataset.id}) was uploaded, but its anomaly results could not be retrieved: ${fetchErr?.message || 'Unknown error'}.`
      )
      setAnalysisStatus('idle')
      setAnalysisProgress({ step: 0, percent: 0 })
      return
    }

    setAnalysisProgress({ step: 3, percent: 90 })

    try {
      const rawToParse = fileContent || (await activeFile.text())
      const { headers, rows } = parseCSV(rawToParse)
      const mapped = mapBackendAnalysisToDashboard({
        headers,
        rows,
        uploadResponse: uploadResp,
        anomalies: backendAnomalies,
      })

      setHistoryList((prev) => [
        {
          id: `db-${uploadResp.dataset.id}`,
          datasetId: uploadResp.dataset.id,
          file: uploadResp.dataset.filename,
          date: new Date().toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric',
          }),
          results: mapped.results,
        },
        ...prev,
      ])

      setAnalysisData(mapped)
      setAnalysisProgress({ step: 3, percent: 100 })
      setAnalysisStatus('done')
      setTimeout(() => {
        setCurrentPage('results')
      }, 300)
    } catch (err) {
      console.error('Error mapping backend analysis:', err)
      setUploadError(err?.message || 'Failed to parse uploaded CSV for display.')
      setAnalysisStatus('idle')
      setAnalysisProgress({ step: 0, percent: 0 })
    }
  }

  // Open File Modal focused on specific metric
  function handleInspectMetric(metricKey) {
    setModalFocusedMetric(metricKey)
    setIsModalOpen(true)
  }

  // Open File Modal generally
  function handleOpenInspectModal() {
    setModalFocusedMetric(null)
    setIsModalOpen(true)
  }

  const hasAnalysis = Boolean(analysisData)

  return (
    <div className="min-h-screen bg-zinc-50 font-sans text-zinc-900 transition-colors antialiased dark:bg-zinc-950 dark:text-zinc-100">
      {/* Top Global Navigation Bar */}
      <header className="sticky top-0 z-40 border-b border-zinc-200/80 bg-white/80 backdrop-blur-md dark:border-zinc-800/80 dark:bg-zinc-900/80">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
          {/* Logo */}
          <div
            role="button"
            tabIndex={0}
            onClick={() => setCurrentPage('landing')}
            className="flex cursor-pointer items-center gap-2.5"
          >
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-white shadow-sm dark:bg-blue-500">
              <Activity className="h-4 w-4" />
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="text-sm font-bold tracking-tight text-zinc-900 dark:text-zinc-100">
                  MetricWatch
                </span>
                <span className="rounded bg-blue-500/10 px-1.5 py-0.2 font-mono text-[9px] font-semibold text-blue-600 dark:text-blue-400">
                  v2.0
                </span>
              </div>
              <p className="text-[10px] text-zinc-500 dark:text-zinc-400">
                Business Anomaly &amp; AI Intelligence
              </p>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="flex items-center gap-1 text-xs">
            <button
              type="button"
              onClick={() => setCurrentPage('landing')}
              className={`rounded-lg px-3 py-1.5 font-medium transition-all ${
                currentPage === 'landing'
                  ? 'bg-zinc-100 text-zinc-900 font-semibold dark:bg-zinc-800 dark:text-zinc-100'
                  : 'text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100'
              }`}
            >
              Overview
            </button>

            <button
              type="button"
              onClick={() => setCurrentPage('upload')}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-medium transition-all ${
                currentPage === 'upload'
                  ? 'bg-zinc-100 text-zinc-900 font-semibold dark:bg-zinc-800 dark:text-zinc-100'
                  : 'text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100'
              }`}
            >
              <UploadCloud className="h-3.5 w-3.5" />
              <span>Upload &amp; Analyze</span>
            </button>

            <button
              type="button"
              onClick={() => setCurrentPage('results')}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-medium transition-all ${
                currentPage === 'results'
                  ? 'bg-zinc-100 text-zinc-900 font-semibold dark:bg-zinc-800 dark:text-zinc-100'
                  : 'text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100'
              }`}
            >
              <Sparkles className="h-3.5 w-3.5 text-blue-600 dark:text-blue-400" />
              <span>Audit Results</span>
              {hasAnalysis && (
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              )}
            </button>

            {hasAnalysis && (
              <button
                type="button"
                onClick={handleOpenInspectModal}
                className="hidden items-center gap-1.5 rounded-lg border border-red-200 bg-red-50/70 px-2.5 py-1.5 font-medium text-red-700 transition-all hover:bg-red-100 dark:border-red-900/50 dark:bg-red-950/40 dark:text-red-300 dark:hover:bg-red-900/40 sm:flex"
                title="Inspect in raw file pop-up"
              >
                <Eye className="h-3.5 w-3.5" />
                <span>File Anomaly Pop-up</span>
              </button>
            )}
          </nav>

          {/* Right: Backend Status & Theme Toggle */}
          <div className="flex items-center gap-3">
            <div
              className={`flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium border ${
                backendStatus === 'connected'
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-900/60 dark:bg-emerald-950/40 dark:text-emerald-300'
                  : backendStatus === 'offline'
                  ? 'border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-300'
                  : 'border-zinc-200 bg-zinc-50 text-zinc-600 dark:border-zinc-800 dark:bg-zinc-800 dark:text-zinc-400'
              }`}
              title={
                backendStatus === 'connected'
                  ? 'FastAPI & PostgreSQL Backend Connected'
                  : 'Backend API unreachable, using client analysis engine'
              }
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  backendStatus === 'connected'
                    ? 'bg-emerald-500 animate-pulse'
                    : backendStatus === 'offline'
                    ? 'bg-amber-500'
                    : 'bg-zinc-400'
                }`}
              />
              <span className="font-mono text-[11px]">
                {backendStatus === 'connected'
                  ? 'API Live'
                  : backendStatus === 'offline'
                  ? 'Client Engine'
                  : 'Connecting...'}
              </span>
            </div>

            <button
              type="button"
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
              aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
              className="flex h-8 w-8 items-center justify-center rounded-lg border border-zinc-200 text-zinc-600 transition-colors hover:bg-zinc-100 focus-visible:outline-2 focus-visible:outline-blue-600 dark:border-zinc-700 dark:text-zinc-300 dark:hover:bg-zinc-800"
            >
              {theme === 'dark' ? (
                <Sun className="h-4 w-4" />
              ) : (
                <Moon className="h-4 w-4" />
              )}
            </button>
          </div>
        </div>
      </header>

      {/* Main App Content Body */}
      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        {currentPage === 'landing' && (
          <LandingPage
            onNavigateToUpload={() => setCurrentPage('upload')}
            onLoadDemoData={handleLoadSampleData}
          />
        )}

        {currentPage === 'upload' && (
          <UploadPage
            file={file}
            fileMeta={fileMeta}
            status={analysisStatus}
            analysisProgress={analysisProgress}
            uploadError={uploadError}
            onFileSelect={handleFileSelect}
            onFileClear={handleFileClear}
            onAnalyze={handleRunAnalysis}
            onLoadSampleData={handleLoadSampleData}
            sensitivity={sensitivity}
            setSensitivity={setSensitivity}
          />
        )}

        {currentPage === 'results' && (
          <ResultsDashboard
            analysisData={analysisData}
            fileName={fileName}
            onInspectFile={handleOpenInspectModal}
            onInspectMetric={handleInspectMetric}
            onNavigateToUpload={() => setCurrentPage('upload')}
            historyList={historyList}
          />
        )}
      </main>

      {/* Anomaly File Inspection Modal Pop-up */}
      <FileAnomalyModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        analysisData={analysisData}
        fileName={fileName}
        initialFocusedMetric={modalFocusedMetric}
      />
    </div>
  )
}

