import { useState } from 'react'
import { Bot, Send, Sparkles, X, ShieldAlert } from 'lucide-react'
import { assistantApi } from '../services/api'

export default function AssistantWidget({ isOpen, onClose, activePredictionId = null }) {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Hello! I am the MediPredict AI Healthcare Assistant. Ask me to explain any clinical parameter (glucose, cholesterol, creatinine, albumin), your SHAP/LIME risk factors, or when to consult a healthcare professional.',
      suggestions: [
        'Explain my latest prediction result',
        'What do SHAP and LIME scores mean?',
        'What is a healthy serum creatinine range?',
      ],
    },
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)

  if (!isOpen) return null

  const sendMessage = async (textOverride) => {
    const query = (textOverride ?? input).trim()
    if (!query || sending) return

    setMessages((prev) => [...prev, { role: 'user', text: query }])
    if (!textOverride) setInput('')
    setSending(true)

    try {
      const res = await assistantApi.chat({
        message: query,
        prediction_id: activePredictionId,
      })
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.data.reply,
          suggestions: res.data.suggested_questions || [],
        },
      ])
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: 'Unable to reach the assistant service right now. Please try again in a moment.',
          suggestions: [],
        },
      ])
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="fixed bottom-4 right-4 z-50 w-[390px] max-w-[calc(100vw-2rem)] h-[540px] max-h-[82vh] flex flex-col rounded-2xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 shadow-2xl overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3 bg-gradient-to-r from-sky-600 to-teal-600 text-white">
        <div className="flex items-center gap-2.5">
          <div className="p-1.5 rounded-lg bg-white/20">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-semibold">AI Healthcare Assistant</h3>
            <p className="text-[11px] text-sky-100">Educational Risk & Biomarker Guide</p>
          </div>
        </div>
        <button onClick={onClose} className="p-1 rounded-lg hover:bg-white/20 transition" aria-label="Close assistant">
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="px-3 py-1.5 bg-amber-50 dark:bg-amber-950/60 border-b border-amber-200 dark:border-amber-800/60 flex items-center gap-1.5 text-[11px] text-amber-800 dark:text-amber-200">
        <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
        <span>Educational guidance only — does not diagnose or prescribe.</span>
      </div>

      <div className="flex-1 overflow-y-auto p-3.5 space-y-3">
        {messages.map((m, idx) => (
          <div key={idx} className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}>
            <div
              className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed whitespace-pre-line ${
                m.role === 'user'
                  ? 'bg-sky-600 text-white rounded-br-sm'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-100 rounded-bl-sm'
              }`}
            >
              {m.text}
            </div>
            {m.role === 'assistant' && m.suggestions?.length > 0 && idx === messages.length - 1 && (
              <div className="flex flex-wrap gap-1.5 mt-2">
                {m.suggestions.map((s, i) => (
                  <button
                    key={i}
                    onClick={() => sendMessage(s)}
                    className="inline-flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-full bg-sky-50 dark:bg-sky-950/70 text-sky-700 dark:text-sky-300 border border-sky-200 dark:border-sky-800 hover:bg-sky-100 dark:hover:bg-sky-900 transition"
                  >
                    <Sparkles className="w-3 h-3" />
                    {s}
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}
        {sending && (
          <div className="text-xs text-slate-500 dark:text-slate-400 animate-pulse">
            Reviewing clinical context...
          </div>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault()
          sendMessage()
        }}
        className="p-3 border-t border-slate-200 dark:border-slate-800 flex items-center gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about glucose, creatinine, or your risk..."
          className="input-field py-2 text-xs"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="btn-primary px-3 py-2 shrink-0"
          aria-label="Send message"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  )
}
