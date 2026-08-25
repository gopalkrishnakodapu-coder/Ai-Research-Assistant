import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const api = axios.create({ baseURL: API_BASE })

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export interface Paper {
  id: string
  title: string
  filename: string
  file_type: string
  num_pages: number
  status: 'processing' | 'ready' | 'failed'
  metadata_json: Record<string, any>
  created_at: string
}

export interface SourceRef {
  paper_id: string
  paper_title: string
  page: number | null
  snippet: string
  score: number
}

export interface ChatResponse {
  answer: string
  sources: SourceRef[]
  confidence: number
}

export const AuthAPI = {
  register: (email: string, password: string, full_name?: string) =>
    api.post('/auth/register', { email, password, full_name }),
  login: (email: string, password: string) =>
    api.post('/auth/login', { email, password }),
  me: () => api.get('/auth/me'),
}

export const PapersAPI = {
  upload: (file: File, onProgress?: (pct: number) => void) => {
    const form = new FormData()
    form.append('file', file)
    return api.post<Paper>('/papers/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e) => {
        if (onProgress && e.total) onProgress(Math.round((e.loaded / e.total) * 100))
      },
    })
  },
  list: () => api.get<Paper[]>('/papers'),
  get: (id: string) => api.get<Paper>(`/papers/${id}`),
  remove: (id: string) => api.delete(`/papers/${id}`),
}

export const ChatAPI = {
  send: (message: string, paper_id?: string) =>
    api.post<ChatResponse>('/chat', { message, paper_id }),
  history: (paper_id?: string) => api.get('/chat/history', { params: { paper_id } }),
}

export const SummarizeAPI = {
  run: (paper_id: string, mode: string) => api.post('/summarize', { paper_id, mode }),
}

export const CompareAPI = {
  run: (paper_id_a: string, paper_id_b: string) => api.post('/compare', { paper_id_a, paper_id_b }),
}

export const CitationsAPI = {
  generate: (paper_id: string, styles: string[]) => api.post('/citations', { paper_id, styles }),
}

export const GapsAPI = {
  find: (paper_id: string) => api.post(`/gaps/${paper_id}`),
}

export const SearchAPI = {
  run: (q: string) => api.get('/search', { params: { q } }),
}


export const ResearchAPI = {
  review: (paper_ids: string[], title: string, research_question?: string) => api.post('/literature/review', { paper_ids, title, research_question }),
  quiz: (paper_id: string, count = 10, difficulty = 'mixed') => api.post('/quiz', { paper_id, count, difficulty }),
  mindmap: (paper_id: string) => api.post('/mindmap', { paper_id }),
  write: (paper_ids: string[], task: string, instructions?: string) => api.post('/writing', { paper_ids, task, instructions }),
  content: (paper_id: string) => api.get(`/papers/${paper_id}/content`),
  notes: (paper_id: string) => api.get(`/notes/${paper_id}`),
  addNote: (paper_id: string, content: string, page_number?: number, is_bookmark = false) => api.post(`/notes/${paper_id}`, { content, page_number, is_bookmark }),
  deleteNote: (note_id: string) => api.delete(`/notes/${note_id}`),
}
