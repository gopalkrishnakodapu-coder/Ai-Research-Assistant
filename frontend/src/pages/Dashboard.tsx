import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { FileText, Clock, CheckCircle2, XCircle, Loader2 } from 'lucide-react'
import { PapersAPI, Paper } from '../services/api'

const statusConfig = {
  ready: { icon: CheckCircle2, color: 'text-green-600', label: 'Ready' },
  processing: { icon: Loader2, color: 'text-amber-500', label: 'Processing' },
  failed: { icon: XCircle, color: 'text-red-500', label: 'Failed' },
}

export default function Dashboard() {
  const [papers, setPapers] = useState<Paper[]>([])
  const [loading, setLoading] = useState(true)

  async function load() {
    const res = await PapersAPI.list()
    setPapers(res.data)
    setLoading(false)
  }

  useEffect(() => {
    load()
    const interval = setInterval(load, 4000) // poll for processing -> ready transitions
    return () => clearInterval(interval)
  }, [])

  const stats = [
    { label: 'Total papers', value: papers.length },
    { label: 'Ready', value: papers.filter((p) => p.status === 'ready').length },
    { label: 'Processing', value: papers.filter((p) => p.status === 'processing').length },
  ]

  return (
    <div className="p-8 max-w-5xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-gray-900 dark:text-white">Dashboard</h1>
          <p className="text-sm text-gray-500 mt-1">Your uploaded papers and research statistics</p>
        </div>
        <Link to="/upload" className="bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium px-4 py-2 rounded-lg">
          Upload paper
        </Link>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-8">
        {stats.map((s) => (
          <div key={s.label} className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-xl p-5">
            <div className="text-2xl font-semibold text-gray-900 dark:text-white">{s.value}</div>
            <div className="text-sm text-gray-500 mt-1">{s.label}</div>
          </div>
        ))}
      </div>

      <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-xl overflow-hidden">
        <div className="px-5 py-3 border-b border-gray-200 dark:border-gray-800 font-medium text-sm text-gray-700 dark:text-gray-300">
          Uploaded papers
        </div>
        {loading ? (
          <div className="p-8 text-center text-gray-400 text-sm">Loading...</div>
        ) : papers.length === 0 ? (
          <div className="p-10 text-center">
            <FileText className="mx-auto text-gray-300 mb-3" size={36} />
            <p className="text-gray-500 text-sm">No papers yet. Upload your first paper to get started.</p>
          </div>
        ) : (
          <ul className="divide-y divide-gray-100 dark:divide-gray-800">
            {papers.map((p) => {
              const cfg = statusConfig[p.status]
              const Icon = cfg.icon
              return (
                <li key={p.id} className="px-5 py-3 flex items-center justify-between hover:bg-gray-50 dark:hover:bg-gray-800/50">
                  <div className="flex items-center gap-3 min-w-0">
                    <FileText className="text-gray-400 shrink-0" size={18} />
                    <div className="min-w-0">
                      <Link to={`/reader/${p.id}`} className="text-sm font-medium text-gray-900 dark:text-white truncate hover:text-brand-600">{p.title}</Link>
                      <div className="text-xs text-gray-500 flex items-center gap-1">
                        <Clock size={12} /> {new Date(p.created_at).toLocaleString()} · {p.num_pages} pages
                      </div>
                    </div>
                  </div>
                  <div className={`flex items-center gap-1.5 text-xs font-medium ${cfg.color} shrink-0`}>
                    <Icon size={14} className={p.status === 'processing' ? 'animate-spin' : ''} />
                    {cfg.label}
                  </div>
                </li>
              )
            })}
          </ul>
        )}
      </div>
    </div>
  )
}
