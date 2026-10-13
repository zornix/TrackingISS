import { useState, useRef, useEffect } from 'react'
import { postChat } from './api'

/**
 * Satellite Stalker chat panel (designed to sit bottom-center of the dark app).
 * Talks to POST /api/chat, keeps session context across turns, and hands any
 * recommended pass track up to the parent via onTrack({ points, visible }).
 */
export default function Chat({ onTrack }) {
  const [messages, setMessages] = useState([
    { role: 'agent', text: "Ask me what's worth looking up for tonight." },
  ])
  const [input, setInput] = useState('')
  const [thinking, setThinking] = useState(false)
  const sessionId = useRef(null)
  const scrollRef = useRef(null)

  // Auto-scroll to newest message / thinking indicator.
  useEffect(() => {
    const el = scrollRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [messages, thinking])

  const send = async () => {
    const text = input.trim()
    if (!text || thinking) return

    setMessages((m) => [...m, { role: 'user', text }])
    setInput('')
    setThinking(true)

    try {
      const res = await postChat(text, sessionId.current)
      sessionId.current = res.session_id ?? sessionId.current
      setMessages((m) => [...m, { role: 'agent', text: res.reply }])
      if (Array.isArray(res.track) && res.track.length > 0) {
        onTrack?.({ points: res.track, visible: res.visible ?? true })
      }
    } catch (err) {
      setMessages((m) => [
        ...m,
        { role: 'agent', error: true, text: err.message || 'Request failed.' },
      ])
    } finally {
      setThinking(false)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  return (
    <div className="glass w-[420px] max-w-[92vw] flex flex-col overflow-hidden">
      {/* Title bar */}
      <div className="flex items-center gap-2 px-4 py-2.5 border-b border-white/10">
        <span className="iss-dot" />
        <span className="text-sm font-semibold text-white/80 tracking-wide">
          Satellite Stalker
        </span>
      </div>

      {/* Message list */}
      <div
        ref={scrollRef}
        className="passes-scroll flex flex-col gap-2 px-4 py-3 h-64 overflow-y-auto"
      >
        {messages.map((msg, i) => (
          <Bubble key={i} msg={msg} />
        ))}
        {thinking && (
          <div className="self-start text-white/40 text-xs italic animate-pulse px-3 py-2">
            thinking…
          </div>
        )}
      </div>

      {/* Input row */}
      <div className="flex gap-2 p-3 border-t border-white/10">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={thinking}
          placeholder="What's flying over tonight?"
          className="
            flex-1 bg-white/5 border border-white/10 rounded-lg
            px-3 py-2 text-sm text-white placeholder-white/25
            outline-none focus:border-iss-cyan/50 focus:bg-white/10
            transition-colors disabled:opacity-50
          "
        />
        <button
          onClick={send}
          disabled={thinking || !input.trim()}
          className="
            px-4 rounded-lg text-sm font-semibold
            bg-iss-cyan/15 border border-iss-cyan/40 text-iss-cyan
            hover:bg-iss-cyan/25 transition-colors
            disabled:opacity-40 disabled:cursor-not-allowed
          "
        >
          Send
        </button>
      </div>
    </div>
  )
}

function Bubble({ msg }) {
  const isUser = msg.role === 'user'
  const base =
    'max-w-[80%] px-3 py-2 rounded-xl text-sm leading-snug whitespace-pre-wrap break-words'

  if (isUser) {
    return (
      <div className={`self-end ${base} bg-iss-cyan/15 border border-iss-cyan/30 text-iss-cyan`}>
        {msg.text}
      </div>
    )
  }

  return (
    <div
      className={`self-start ${base} border ${
        msg.error
          ? 'bg-red-500/15 border-red-400/30 text-red-300'
          : 'bg-white/5 border-white/10 text-white/80'
      }`}
    >
      {msg.text}
    </div>
  )
}
