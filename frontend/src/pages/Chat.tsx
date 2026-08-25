import { useEffect, useState, useRef } from 'react'
import { Send, FileText, Loader2 } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import { PapersAPI, ChatAPI, Paper, SourceRef } from '../services/api'

interface Message {
  role: 'user' | 'assistant'
  content: string
  sources?: SourceRef[]
}

export default function Chat() {
  const [papers, setPapers] = useState<Paper[]>([])
  const [selectedPaper, setSelectedPaper] = useState<string>('') // '' = search across all papers
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    PapersAPI.list().then((res) => setPapers(res.data.filter((p) => p.status === 'ready')))
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function send() {
    if (!input.trim() || loading) return
    const userMsg: Message = { role: 'user', content: input }
    setMessages((prev) => [...prev, userMsg])
    setInput('')
    setLoading(true)
    try {
      const res = await ChatAPI.send(userMsg.content, selectedPaper || undefined)
      setMessages((prev) => [...prev, { role: 'assistant', content: res.data.answer, sources: res.data.sources }])
    } catch {
      setMessages((prev) => [...prev, { role: 'assistant', content: 'Something went wrong answering that. Please try again.' }])
    } finally {
      setLoading(false)
    }
  }

  const suggestions = ['Explain this paper', 'What dataset is used?', 'What are the limitations?', 'What is the novelty?']

  return (
    <div className="flex flex-col h-full">
      <div className="px-8 py-4 border-b border-gray-200 dark:border-gray-800 flex items-center justify-between">
        <h1 className="text-lg font-semibold text-gray-900 dark:text-white">Chat with your papers</h1>
        <select
          value={selectedPaper}
          onChange={(e) => setSelectedPaper(e.target.value)}
          className="text-sm border border-gray-300 dark:border-gray-700 dark:bg-gray-800 rounded-lg px-3 py-1.5"
        >
          <option value="">All papers (semantic search)</option>
          {papers.map((p) => (
            <option key={p.id} value={p.id}>{p.title}</option>
          ))}
        </select>
      </div>

      <div className="flex-1 overflow-y-auto px-8 py-6 space-y-5 max-w-3xl w-full mx-auto">
        {messages.length === 0 && (
          <div className="text-center pt-16">
            <FileText className="mx-auto text-gray-300 mb-3" size={32} />
            <p className="text-sm text-gray-500 mb-4">Ask anything about your uploaded papers</p>
            <div className="flex flex-wrap justify-center gap-2">
              {suggestions.map((s) => (
                <button key={s} onClick={() => setInput(s)}
                  className="text-xs px-3 py-1.5 rounded-full border border-gray-300 dark:border-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800">
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[85%] rounded-xl px-4 py-3 text-sm ${
              m.role === 'user' ? 'bg-brand-600 text-white' : 'bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 text-gray-800 dark:text-gray-200'
            }`}>
              <ReactMarkdown>{m.content}</ReactMarkdown>
              {m.sources && m.sources.length > 0 && (
                <div className="mt-3 pt-3 border-t border-gray-100 dark:border-gray-800 space-y-1.5">
                  {m.sources.map((s, j) => (
                    <div key={j} className="text-xs text-gray-500">
                      <span className="font-medium text-gray-700 dark:text-gray-300">{s.paper_title}</span>
                      {s.page && <span> · p. {s.page}</span>}
                      <span> · {(s.score * 100).toFixed(0)}% match</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex items-center gap-2 text-sm text-gray-400">
            <Loader2 size={14} className="animate-spin" /> Thinking...
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="px-8 py-4 border-t border-gray-200 dark:border-gray-800">
        <div className="max-w-3xl mx-auto flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && send()}
            placeholder="Ask a question about your papers..."
            className="flex-1 border border-gray-300 dark:border-gray-700 dark:bg-gray-800 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
          <button onClick={send} disabled={loading}
            className="bg-brand-600 hover:bg-brand-700 text-white px-4 py-2.5 rounded-lg disabled:opacity-60">
            <Send size={16} />
          </button>
        </div>
      </div>
    </div>
  )
}
