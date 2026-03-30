import { useState, useEffect, useRef } from 'react'
import axios from 'axios'
import { 
  Download, AlertTriangle, 
  Loader2, CheckCircle2, ShieldCheck, 
  Type, LayoutGrid, AlertCircle, XCircle, ChevronDown, ChevronUp, FileSearch
} from 'lucide-react'
import './App.css'

// 環境変数からAPIのベースURLを取得 (Vercelデプロイ時はVITE_API_BASE_URLを設定)
const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

type ViewState = 'UPLOAD' | 'PROCESSING' | 'RESULT'

const statusMap: Record<string, string> = {
  'uploaded': 'アップロード完了',
  'parsing': 'PDF解析中...',
  'chunking': 'チャンク分割中...',
  'translating': 'AI翻訳中...',
  'rendering': 'PDF再構築中...',
  'completed': '完了しました',
  'error': 'エラー発生'
}

function App() {
  const [view, setView] = useState<ViewState>('UPLOAD')
  const [file, setFile] = useState<File | null>(null)
  const [jobId, setJobId] = useState<string | null>(null)
  const [doc, setDoc] = useState<any | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showLogs, setShowLogs] = useState(false)
  
  // Settings
  const [fontFamily, setFontFamily] = useState('Noto Sans CJK JP')
  const [scope, setScope] = useState('all')
  const [isMock, setIsMock] = useState(false)
  
  const fileInputRef = useRef<HTMLInputElement>(null)

  // Status polling
  useEffect(() => {
    let interval: any
    if (jobId && view === 'PROCESSING') {
      interval = setInterval(async () => {
        try {
          const res = await axios.get(`${API_BASE}/status/${jobId}`)
          const data = res.data
          setDoc(data)
          
          if (data.status === 'completed') {
            setView('RESULT')
            clearInterval(interval)
          } else if (data.status === 'error') {
            setError('致命的なエラーにより処理が中断されました')
            clearInterval(interval)
          }
        } catch (err) {
          console.error(err)
        }
      }, 2000)
    }
    return () => clearInterval(interval)
  }, [jobId, view])

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0])
      setError(null)
    }
  }

  const handleUpload = async () => {
    if (!file) return
    setLoading(true)
    setError(null)
    setDoc(null)

    const formData = new FormData()
    formData.append('file', file)
    formData.append('font_family', fontFamily)
    formData.append('translation_scope', scope)
    formData.append('is_mock', String(isMock))

    try {
      const res = await axios.post(`${API_BASE}/upload`, formData)
      setJobId(res.data.job_id)
      setView('PROCESSING')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'アップロードに失敗しました')
    } finally {
      setLoading(false)
    }
  }

  const handleDownload = () => {
    if (jobId) {
      window.open(`${API_BASE}/download/${jobId}`, '_blank')
    }
  }

  // Statistics Calculation
  const getStats = () => {
    if (!doc) return { success: 0, resized: 0, overflow: 0, skipped: 0, failed: 0, total: 0 }
    let success = 0, resized = 0, overflow = 0, skipped = 0, failed = 0, total = 0
    
    doc.chunks.forEach((c: any) => {
      c.pages.forEach((p: any) => {
        p.blocks.forEach((b: any) => {
          total++
          if (b.translation_status === 'error') failed++
          else if (b.layout_status === 'fit') success++
          else if (b.layout_status === 'resized') resized++
          else if (b.layout_status === 'overflow') overflow++
          else if (b.layout_status === 'skipped') skipped++
        })
      })
    })
    return { success, resized, overflow, skipped, failed, total }
  }

  const stats = getStats()
  const failedChunks = doc?.chunks.filter((c: any) => c.status === 'error') || []
  const hasPartialSuccess = doc?.status === 'completed' && failedChunks.length > 0
  const qualityRate = stats.total > 0 ? (stats.success + stats.resized) / stats.total : 0

  return (
    <div className="app-container">
      <header className="header" style={{ display: 'flex', alignItems: 'center', gap: '1rem', width: '100%', maxWidth: '640px', justifyContent: 'center' }}>
        <div style={{ background: 'linear-gradient(135deg, #0ea5e9, #6366f1)', padding: '0.6rem', borderRadius: '0.75rem' }}>
          <ShieldCheck size={32} color="white" />
        </div>
        <div style={{ textAlign: 'left' }}>
          <h1 style={{ margin: 0, fontSize: '1.8rem' }}>MedTranslate AI</h1>
          <p style={{ margin: 0, color: '#64748b', fontSize: '0.813rem', fontWeight: 500 }}>医学論文・高品質レイアウト保持型翻訳</p>
        </div>
      </header>

      <main className="main-card">
        {/* VIEW: UPLOAD */}
        {view === 'UPLOAD' && (
          <div className="view-upload">
            <div className="upload-area" onClick={() => fileInputRef.current?.click()}>
              <FileSearch className="upload-icon" size={48} color="#0ea5e9" style={{ margin: '0 auto 1rem', opacity: 0.8 }} />
              <p style={{ fontWeight: 700, fontSize: '1.1rem' }}>{file ? file.name : 'PDF論文を選択'}</p>
              <p style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.5rem' }}>
                2段組や複雑な図表を含む医学論文に対応
              </p>
              <input type="file" hidden accept=".pdf" ref={fileInputRef} onChange={handleFileChange} />
            </div>

            <div className="settings-grid">
              <div className="setting-item">
                <label><LayoutGrid size={14} style={{ display: 'inline', marginRight: '0.25rem', verticalAlign: 'middle' }} /> 翻訳対象</label>
                <select value={scope} onChange={(e) => setScope(e.target.value)}>
                  <option value="all">論文全体 (Table/Caption含む)</option>
                  <option value="body_only">本文・抄録のみ</option>
                  <option value="captions_only">図表のキャプションのみ</option>
                </select>
              </div>
              <div className="setting-item">
                <label><Type size={14} style={{ display: 'inline', marginRight: '0.25rem', verticalAlign: 'middle' }} /> フォント</label>
                <select value={fontFamily} onChange={(e) => setFontFamily(e.target.value)}>
                  <option value="Noto Sans CJK JP">Noto Sans (ゴシック)</option>
                  <option value="Noto Serif CJK JP">Noto Serif (明朝)</option>
                </select>
              </div>
            </div>

            <div style={{ marginTop: '1.5rem', backgroundColor: '#f8fafc', padding: '1rem', borderRadius: '0.75rem', border: '1px solid #e2e8f0' }}>
              <label style={{ display: 'flex', alignItems: 'center', cursor: 'pointer', fontSize: '0.813rem' }}>
                <input type="checkbox" checked={isMock} onChange={(e) => setIsMock(e.target.checked)} style={{ marginRight: '0.6rem', width: '1.1rem', height: '1.1rem' }} />
                <span><b>動作検証モード (Mock)</b> - APIを消費せずレイアウト確認のみ行う</span>
              </label>
            </div>

            <button className="btn btn-primary" style={{ marginTop: '2rem', height: '3.5rem' }} disabled={!file || loading} onClick={handleUpload}>
              {loading ? <Loader2 className="loading-spinner" style={{ margin: '0 auto' }} /> : '解析と翻訳を開始'}
            </button>
          </div>
        )}

        {/* VIEW: PROCESSING */}
        {view === 'PROCESSING' && (
          <div className="view-processing">
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem', alignItems: 'flex-end' }}>
              <span style={{ fontWeight: 800, color: '#0369a1', fontSize: '1rem' }}>
                {statusMap[doc?.status] || '準備中...'}
              </span>
              <span style={{ fontWeight: 800, fontSize: '1.25rem' }}>{Math.round(doc?.progress || 0)}%</span>
            </div>
            
            <div style={{ height: '0.875rem', backgroundColor: '#f1f5f9', borderRadius: '1rem', overflow: 'hidden', marginBottom: '2rem', boxShadow: 'inset 0 2px 4px rgba(0,0,0,0.05)' }}>
              <div style={{ height: '100%', width: `${doc?.progress || 0}%`, background: 'linear-gradient(to right, #38bdf8, #6366f1)', transition: 'width 0.4s ease' }}></div>
            </div>

            <div 
              style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', cursor: 'pointer', padding: '0.5rem 0' }}
              onClick={() => setShowLogs(!showLogs)}
            >
              <h4 style={{ fontSize: '0.875rem', color: '#475569' }}>チャンク処理の詳細</h4>
              {showLogs ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
            </div>

            {showLogs && (
              <div className="chunk-monitor" style={{ marginTop: '0.5rem' }}>
                {doc?.chunks.map((c: any) => (
                  <div key={c.chunk_id} className={`chunk-row ${c.status === 'processing' ? 'active-row' : ''}`}>
                    <div className="chunk-id" style={{ display: 'flex', alignItems: 'center' }}>
                      {c.status === 'completed' && <CheckCircle2 size={12} color="#10b981" style={{ marginRight: '0.4rem' }} />}
                      {c.status === 'error' && <XCircle size={12} color="#ef4444" style={{ marginRight: '0.4rem' }} />}
                      {c.chunk_id}
                    </div>
                    <div className="chunk-pages" style={{ fontSize: '0.75rem' }}>Page {c.page_start}-{c.page_end}</div>
                    <div className={`chunk-status-chip status-${c.status}`} style={{ fontSize: '0.65rem' }}>{c.status}</div>
                    {c.retry_count > 0 && <span style={{ marginLeft: '0.5rem', color: '#f59e0b', fontSize: '0.65rem' }}>再試行:{c.retry_count}</span>}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* VIEW: RESULT */}
        {view === 'RESULT' && (
          <div className="view-result">
            {hasPartialSuccess && (
              <div className="warning-alert" style={{ backgroundColor: '#fff7ed', border: '1px solid #ffedd5', color: '#9a3412', marginBottom: '2rem' }}>
                <AlertCircle size={24} color="#f97316" />
                <div className="warning-text">
                  <h4 style={{ color: '#9a3412' }}>不完全な翻訳結果</h4>
                  <p>一部のページ（計 {failedChunks.length} チャンク）の翻訳に失敗したため、原文のまま出力されています。</p>
                </div>
              </div>
            )}

            <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
              <div style={{ display: 'inline-flex', padding: '1rem', backgroundColor: qualityRate > 0.9 ? '#ecfdf5' : '#fffbeb', borderRadius: '50%', marginBottom: '1rem' }}>
                {qualityRate > 0.9 ? <CheckCircle2 size={40} color="#10b981" /> : <AlertTriangle size={40} color="#f59e0b" />}
              </div>
              <h2 style={{ fontSize: '1.6rem', fontWeight: 800 }}>処理完了レポート</h2>
              <p style={{ color: '#64748b', fontSize: '0.875rem' }}>品質スコア: <b>{(qualityRate * 100).toFixed(1)}%</b></p>
            </div>

            <div className="result-stats" style={{ gridTemplateColumns: 'repeat(5, 1fr)', gap: '0.5rem' }}>
              <div className="stat-card" style={{ padding: '0.75rem' }}>
                <span className="stat-value" style={{ fontSize: '1.25rem' }}>{stats.success}</span>
                <span className="stat-label">成功</span>
              </div>
              <div className="stat-card" style={{ padding: '0.75rem' }}>
                <span className="stat-value" style={{ fontSize: '1.25rem', color: '#f59e0b' }}>{stats.resized}</span>
                <span className="stat-label">調整済</span>
              </div>
              <div className="stat-card" style={{ padding: '0.75rem' }}>
                <span className="stat-value" style={{ fontSize: '1.25rem', color: '#ef4444' }}>{stats.overflow}</span>
                <span className="stat-label">溢れ</span>
              </div>
              <div className="stat-card" style={{ padding: '0.75rem' }}>
                <span className="stat-value" style={{ fontSize: '1.25rem', color: '#94a3b8' }}>{stats.skipped}</span>
                <span className="stat-label">対象外</span>
              </div>
              <div className="stat-card" style={{ padding: '0.75rem' }}>
                <span className="stat-value" style={{ fontSize: '1.25rem', color: '#b91c1c' }}>{stats.failed}</span>
                <span className="stat-label">失敗</span>
              </div>
            </div>

            <div style={{ backgroundColor: '#fcfcfd', border: '1px solid #e2e8f0', borderRadius: '0.75rem', padding: '1.2rem', marginTop: '1.5rem' }}>
              <h4 style={{ fontSize: '0.875rem', marginBottom: '0.75rem', color: '#1e293b' }}>最終サマリー</h4>
              <table style={{ width: '100%', fontSize: '0.813rem', borderCollapse: 'collapse' }}>
                <tbody>
                  <tr style={{ borderBottom: '1px solid #f1f5f9' }}><td style={{ padding: '0.4rem 0', color: '#64748b' }}>ファイル名</td><td style={{ textAlign: 'right', fontWeight: 600 }}>{doc?.file_name}</td></tr>
                  <tr style={{ borderBottom: '1px solid #f1f5f9' }}><td style={{ padding: '0.4rem 0', color: '#64748b' }}>総ページ数</td><td style={{ textAlign: 'right', fontWeight: 600 }}>{doc?.total_pages} P</td></tr>
                  <tr style={{ borderBottom: '1px solid #f1f5f9' }}><td style={{ padding: '0.4rem 0', color: '#64748b' }}>失敗チャンク</td><td style={{ textAlign: 'right', fontWeight: 600, color: failedChunks.length > 0 ? '#ef4444' : 'inherit' }}>{failedChunks.length}</td></tr>
                  <tr><td style={{ padding: '0.4rem 0', color: '#64748b' }}>使用フォント</td><td style={{ textAlign: 'right', fontWeight: 600 }}>{doc?.app_settings.font_family_japanese}</td></tr>
                </tbody>
              </table>
            </div>

            <button className="btn download-btn" onClick={handleDownload} style={{ height: '4rem', marginTop: '2rem', fontSize: '1.1rem', boxShadow: '0 10px 15px -3px rgba(16, 185, 129, 0.2)' }}>
              <Download size={22} style={{ marginRight: '0.75rem' }} />
              翻訳済みPDFを保存する
            </button>

            <button className="btn" style={{ marginTop: '1rem', background: 'white', border: '1px solid #e2e8f0', color: '#64748b' }} onClick={() => setView('UPLOAD')}>
              別のファイルを解析
            </button>
          </div>
        )}

        {error && (
          <div style={{ marginTop: '1.5rem', padding: '1rem', backgroundColor: '#fef2f2', border: '1px solid #fee2e2', borderRadius: '0.75rem', color: '#b91c1c', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <AlertCircle size={20} />
            <p style={{ fontSize: '0.875rem', fontWeight: 500 }}>{error}</p>
          </div>
        )}
      </main>

      <footer style={{ marginTop: '3.5rem', color: '#94a3b8', fontSize: '0.75rem', textAlign: 'center', paddingBottom: '2rem' }}>
        <p>MedTranslate AI v1.0.0 | High-fidelity Medical Document Processor</p>
      </footer>
    </div>
  )
}

export default App
