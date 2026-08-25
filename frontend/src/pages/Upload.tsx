import { useState, useRef, DragEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { UploadCloud, FileText, X } from 'lucide-react'
import { PapersAPI } from '../services/api'

export default function UploadPage() {
  const [files, setFiles] = useState<File[]>([])
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState<Record<string, number>>({})
  const [dragActive, setDragActive] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const navigate = useNavigate()

  function addFiles(fileList: FileList | null) {
    if (!fileList) return
    const valid = Array.from(fileList).filter((f) => /\.(pdf|docx|txt)$/i.test(f.name))
    setFiles((prev) => [...prev, ...valid])
  }

  function handleDrop(e: DragEvent) {
    e.preventDefault()
    setDragActive(false)
    addFiles(e.dataTransfer.files)
  }

  async function handleUpload() {
    setUploading(true)
    for (const file of files) {
      try {
        await PapersAPI.upload(file, (pct) => setProgress((p) => ({ ...p, [file.name]: pct })))
      } catch {
        setProgress((p) => ({ ...p, [file.name]: -1 }))
      }
    }
    setUploading(false)
    navigate('/dashboard')
  }

  return (
    <div className="p-8 max-w-3xl mx-auto">
      <h1 className="text-2xl font-semibold text-gray-900 dark:text-white mb-1">Upload papers</h1>
      <p className="text-sm text-gray-500 mb-6">Supports PDF, DOCX, and TXT. Multiple files at once.</p>

      <div
        onDragOver={(e) => { e.preventDefault(); setDragActive(true) }}
        onDragLeave={() => setDragActive(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors ${
          dragActive ? 'border-brand-500 bg-brand-50 dark:bg-brand-900/20' : 'border-gray-300 dark:border-gray-700'
        }`}
      >
        <UploadCloud className="mx-auto text-brand-500 mb-3" size={32} />
        <p className="text-sm font-medium text-gray-700 dark:text-gray-300">Drag & drop files here, or click to browse</p>
        <p className="text-xs text-gray-400 mt-1">PDF, DOCX, TXT</p>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.txt"
          className="hidden"
          onChange={(e) => addFiles(e.target.files)}
        />
      </div>

      {files.length > 0 && (
        <div className="mt-6 space-y-2">
          {files.map((f) => (
            <div key={f.name} className="flex items-center justify-between bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-lg px-4 py-3">
              <div className="flex items-center gap-3 min-w-0">
                <FileText className="text-gray-400 shrink-0" size={18} />
                <span className="text-sm text-gray-700 dark:text-gray-300 truncate">{f.name}</span>
              </div>
              {progress[f.name] !== undefined ? (
                <span className="text-xs text-gray-500">
                  {progress[f.name] === -1 ? 'Failed' : `${progress[f.name]}%`}
                </span>
              ) : (
                <button onClick={() => setFiles((prev) => prev.filter((x) => x.name !== f.name))}>
                  <X size={16} className="text-gray-400 hover:text-gray-600" />
                </button>
              )}
            </div>
          ))}

          <button
            onClick={handleUpload}
            disabled={uploading}
            className="mt-4 w-full bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium py-2.5 rounded-lg disabled:opacity-60"
          >
            {uploading ? 'Uploading...' : `Upload ${files.length} file${files.length > 1 ? 's' : ''}`}
          </button>
        </div>
      )}
    </div>
  )
}
