import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Sparkles,
  Send,
  BookOpen,
  History,
  RefreshCw,
  AlertCircle,
  ShieldCheck,
  Database,
  Plus,
  Loader2,
} from 'lucide-react'
import { copilotService } from '../../services/copilotService'
import { useAuth } from '../../context/RoleContext'
import { SectionHeader } from '../ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../ui/Card'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { EmptyState } from '../ui/EmptyState'
import { Skeleton } from '../ui/Skeleton'

const SCOPE_META = {
  employee: {
    title: 'AI Onboarding Copilot',
    subtitle: 'Personalised answers grounded in your live onboarding progress and approved company policies.',
    accent: 'blue',
    placeholder: 'Ask about your pending tasks, leave policy, POSH training, or Day 30 review…',
  },
  manager: {
    title: 'AI Manager Copilot',
    subtitle: 'Team-scoped intelligence separating verified database facts from recommended manager actions.',
    accent: 'violet',
    placeholder: 'Ask which joiners need attention, pending manager tasks, or milestone advice…',
  },
  hr: {
    title: 'AI HR Intelligence Copilot',
    subtitle: 'Organisation-wide analytics and anonymised feedback synthesis grounded in approved policy docs.',
    accent: 'teal',
    placeholder: 'Ask about department completion, recurring bottlenecks, delayed compliance, or policy…',
  },
}

function renderInlineMarkdown(text) {
  return text.split(/(\*\*[^*]+\*\*|\*[^*\n]+\*)/g).map((seg, i) => {
    if (seg.startsWith('**') && seg.endsWith('**') && seg.length > 4) {
      return (
        <strong key={i} className="font-semibold text-[#292A27]">
          {seg.slice(2, -2)}
        </strong>
      )
    }
    if (seg.startsWith('*') && seg.endsWith('*') && seg.length > 2) {
      return (
        <em key={i} className="italic text-slate-900">
          {seg.slice(1, -1)}
        </em>
      )
    }
    return <span key={i}>{seg}</span>
  })
}

function FormattedAnswer({ text }) {
  const lines = (text || '').split('\n')
  return (
    <div className="space-y-1.5 text-[13px] leading-relaxed text-slate-800">
      {lines.map((line, idx) => {
        const trimmed = line.trim()
        if (!trimmed) return <div key={idx} className="h-1" />
        if (trimmed.startsWith('- ') || trimmed.startsWith('* ')) {
          return (
            <div key={idx} className="flex gap-2 pl-2">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-violet-500" />
              <p className="min-w-0">{renderInlineMarkdown(trimmed.slice(2))}</p>
            </div>
          )
        }
        return <p key={idx}>{renderInlineMarkdown(trimmed)}</p>
      })}
    </div>
  )
}

export function CopilotWorkspace({ scope }) {
  const { user } = useAuth()
  const meta = SCOPE_META[scope] || SCOPE_META.employee

  const [ctxData, setCtxData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [conversationId, setConversationId] = useState(null)
  const [messages, setMessages] = useState([])
  const [draft, setDraft] = useState('')
  const [sending, setSending] = useState(false)
  const [chatError, setChatError] = useState(null)
  const [reindexing, setReindexing] = useState(false)
  const [reindexNotice, setReindexNotice] = useState(null)
  const endRef = useRef(null)
  const msgSeqRef = useRef(0)

  const loadContext = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await copilotService.getContext(scope)
      setCtxData(data)
    } catch (err) {
      setError(err?.message || 'Unable to load Copilot context.')
    } finally {
      setLoading(false)
    }
  }, [scope])

  useEffect(() => {
    setConversationId(null)
    setMessages([])
    setChatError(null)
    loadContext()
  }, [loadContext])

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  const openConversation = async (id) => {
    setChatError(null)
    try {
      const data = await copilotService.getConversation(id)
      setConversationId(data.id)
      setMessages(data.messages || [])
    } catch (err) {
      setChatError(err?.message || 'Could not load conversation history.')
    }
  }

  const handleNewChat = () => {
    setConversationId(null)
    setMessages([])
    setChatError(null)
  }

  const handleAsk = async (questionText) => {
    const q = (questionText ?? draft).trim()
    if (!q || sending) return
    setDraft('')
    setChatError(null)

    const seq = ++msgSeqRef.current
    const optimisticUserMsg = {
      id: `tmp-${seq}`,
      sender: 'user',
      content: q,
      citations: [],
    }
    setMessages((prev) => [...prev, optimisticUserMsg])
    setSending(true)

    try {
      const res = await copilotService.ask(q, { scope, conversationId })
      setConversationId(res.conversation_id)
      const aSeq = ++msgSeqRef.current
      setMessages((prev) => [
        ...prev,
        {
          id: `asst-${aSeq}`,
          sender: 'assistant',
          content: res.answer,
          citations: res.citations || [],
          model: res.model,
          fallback_triggered: res.fallback_triggered,
          latency_ms: res.latency_ms,
        },
      ])
      // Refresh conversation list in sidebar silently
      copilotService.getContext(scope).then(setCtxData).catch(() => {})
    } catch (err) {
      setChatError(err?.message || 'Gemini request failed. Please try again.')
    } finally {
      setSending(false)
    }
  }

  const handleReindex = async () => {
    setReindexing(true)
    setReindexNotice(null)
    try {
      const manifest = await copilotService.reindex()
      setReindexNotice(
        `Indexed ${manifest.document_count} approved documents into ${manifest.chunk_count} unique FAISS chunks (${manifest.embedding_model}, dim=${manifest.dimension}).`,
      )
      await loadContext()
    } catch (err) {
      setReindexNotice(err?.message || 'Re-indexing failed.')
    } finally {
      setReindexing(false)
    }
  }

  if (loading && !ctxData) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-80" />
        <Skeleton className="h-96 w-full rounded-xl" />
      </div>
    )
  }

  if (error) {
    return (
      <Card>
        <CardBody>
          <EmptyState
            icon={AlertCircle}
            title="Could not load Copilot workspace"
            description={error}
            action={<Button variant="primary" size="sm" onClick={loadContext}>Retry</Button>}
          />
        </CardBody>
      </Card>
    )
  }

  const statusInfo = ctxData?.status
  const rag = statusInfo?.rag_index
  const summary = ctxData?.context_summary || {}

  return (
    <div className="space-y-6">
      <SectionHeader
        title={meta.title}
        subtitle={meta.subtitle}
        badge={statusInfo?.api_key_configured ? `Gemini Live · ${statusInfo.chat_model}` : 'API Key Missing'}
        badgeVariant={statusInfo?.api_key_configured ? 'violet' : 'rose'}
        actions={
          <>
            <Button variant="secondary" size="sm" onClick={handleNewChat}>
              <Plus className="h-3.5 w-3.5" />
              New Chat
            </Button>
            {user?.role === 'hr' && (
              <Button variant="secondary" size="sm" disabled={reindexing} onClick={handleReindex}>
                <RefreshCw className={`h-3.5 w-3.5 ${reindexing ? 'animate-spin' : ''}`} />
                {reindexing ? 'Re-indexing…' : 'Re-index KB'}
              </Button>
            )}
          </>
        }
      />

      {reindexNotice && (
        <div className="rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-xs font-medium text-teal-900">
          {reindexNotice}
        </div>
      )}

      {!statusInfo?.api_key_configured && (
        <div className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-900">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-rose-600" />
          <span>
            GEMINI_API_KEY is not configured in <code className="font-mono">backend/.env</code>. Real AI responses are disabled until configured.
          </span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Main Chat Surface */}
        <Card className="lg:col-span-2 flex flex-col min-h-[560px]">
          <CardHeader
            icon={Sparkles}
            iconTone="violet"
            title="Grounded Copilot Conversation"
            subtitle={
              rag?.index_ready
                ? `FAISS index ready · ${rag.document_count} approved docs · ${rag.chunk_count} unique chunks (${rag.embedding_model})`
                : 'FAISS index not yet built — HR can run Re-index KB.'
            }
            action={<Badge variant="teal"><ShieldCheck className="h-3 w-3" />RBAC Grounded</Badge>}
          />

          <CardBody className="flex flex-1 flex-col justify-between gap-4">
            <div className="nx-scrollbar flex-1 space-y-4 max-h-[460px] overflow-y-auto pr-1">
              {messages.length === 0 ? (
                <div className="space-y-5 py-6">
                  <EmptyState
                    compact
                    icon={Sparkles}
                    title={`Ask your ${scope.toUpperCase()} Copilot anything`}
                    description="Responses combine your authorised live SQLite data with semantic retrieval from approved AV Elevate policy & onboarding documents."
                  />
                  <div className="space-y-2">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      Suggested Questions
                    </p>
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                      {(ctxData?.suggested_questions || []).map((q) => (
                        <button
                          key={q}
                          type="button"
                          onClick={() => handleAsk(q)}
                          className="rounded-xl border border-slate-200 bg-slate-50/80 px-3.5 py-2.5 text-left text-xs text-slate-700 hover:border-violet-300 hover:bg-violet-50/40 cursor-pointer transition-colors"
                        >
                          &ldquo;{q}&rdquo;
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                messages.map((m) => (
                  <div
                    key={m.id}
                    className={`flex flex-col ${m.sender === 'user' ? 'items-end' : 'items-start'}`}
                  >
                    <div
                      className={`max-w-[92%] rounded-2xl px-4 py-3 ${
                        m.sender === 'user'
                          ? 'bg-[#292A27] text-[#FBFAF6] text-xs leading-relaxed'
                          : 'border border-slate-200 bg-slate-50/70'
                      }`}
                    >
                      {m.sender === 'user' ? (
                        <p>{m.content}</p>
                      ) : (
                        <div className="space-y-3">
                          <FormattedAnswer text={m.content} />
                          <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-200/70">
                            {m.model && (
                              <span className="text-[10px] text-slate-400">
                                {m.model}{m.latency_ms ? ` · ${m.latency_ms}ms` : ''}
                              </span>
                            )}
                            {m.fallback_triggered && (
                              <Badge variant="amber">Insufficient KB Evidence</Badge>
                            )}
                          </div>
                          {m.citations && m.citations.length > 0 && (
                            <div className="space-y-1.5 pt-1">
                              <p className="inline-flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                                <BookOpen className="h-3 w-3" /> Sources Cited ({m.citations.length})
                              </p>
                              <div className="flex flex-wrap gap-1.5">
                                {m.citations.map((c, idx) => (
                                  <span
                                    key={idx}
                                    title={`${c.source_path} (similarity: ${c.score})`}
                                    className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-[#FBFAF6] px-2 py-0.5 text-[10px] font-medium text-slate-600"
                                  >
                                    {c.doc_name} — {c.section}
                                    <span className="text-slate-400">({Math.round(c.score * 100)}%)</span>
                                  </span>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                ))
              )}

              {sending && (
                <div className="flex items-center gap-2.5 rounded-xl border border-violet-100 bg-violet-50/50 px-4 py-3 text-xs text-violet-800 w-fit">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Retrieving approved knowledge &amp; querying Gemini…
                </div>
              )}

              {chatError && (
                <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
                  <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-rose-600" />
                  <span>{chatError}</span>
                </div>
              )}

              <div ref={endRef} />
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault()
                handleAsk(draft)
              }}
              className="flex items-center gap-2 border-t border-slate-100 pt-3"
            >
              <input
                type="text"
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                disabled={sending}
                placeholder={meta.placeholder}
                className="h-10 flex-1 rounded-lg border border-slate-200 bg-[#FBFAF6] px-3.5 text-xs text-[#292A27] focus:border-violet-500 focus:outline-none focus:ring-2 focus:ring-violet-500/20"
              />
              <Button type="submit" variant="primary" size="md" disabled={sending || !draft.trim()}>
                <Send className="h-3.5 w-3.5" />
                Ask
              </Button>
            </form>
          </CardBody>
        </Card>

        {/* Right Context & History Rail */}
        <div className="space-y-5">
          <Card>
            <CardHeader icon={Database} iconTone={meta.accent} title="Authorised Live Context" subtitle="Injected server-side into every prompt." />
            <CardBody className="space-y-2 text-xs">
              {scope === 'employee' && (
                <>
                  <div className="flex justify-between"><span className="text-slate-500">Employee</span><span className="font-semibold text-[#292A27]">{summary.employee}</span></div>
                  <div className="flex justify-between"><span className="text-slate-500">Role</span><span className="text-[#292A27]">{summary.designation}</span></div>
                  <div className="flex justify-between"><span className="text-slate-500">Department</span><span className="text-[#292A27]">{summary.department}</span></div>
                  <div className="flex justify-between"><span className="text-slate-500">Phase</span><span className="text-[#292A27]">{summary.current_phase}</span></div>
                  <div className="flex justify-between"><span className="text-slate-500">Progress</span><span className="font-semibold text-blue-700">{summary.progress_percent}%</span></div>
                  <div className="flex justify-between"><span className="text-slate-500">Pending Tasks</span><span className="text-[#292A27]">{summary.pending_tasks?.length ?? 0}</span></div>
                </>
              )}
              {scope === 'manager' && (
                <>
                  <div className="flex justify-between"><span className="text-slate-500">Manager</span><span className="font-semibold text-[#292A27]">{summary.manager}</span></div>
                  <div className="flex justify-between"><span className="text-slate-500">Assigned Team</span><span className="font-semibold text-violet-700">{summary.stats?.assigned_employees ?? 0} joiners</span></div>
                  <div className="flex justify-between"><span className="text-slate-500">Avg Progress</span><span className="text-[#292A27]">{summary.stats?.avg_progress ?? 0}%</span></div>
                  <div className="flex justify-between"><span className="text-slate-500">Manager Pending</span><span className="text-amber-700 font-medium">{summary.stats?.pending_manager_tasks ?? 0}</span></div>
                  <div className="pt-2 border-t border-slate-100 space-y-1">
                    {(summary.assigned_team || []).map((t) => (
                      <div key={t.name} className="flex justify-between text-[11px]">
                        <span className="text-slate-700">{t.name}</span>
                        <span className="font-medium text-[#292A27]">{t.progress_percent}%</span>
                      </div>
                    ))}
                  </div>
                </>
              )}
              {scope === 'hr' && (
                <>
                  <div className="flex justify-between"><span className="text-slate-500">Active Joiners</span><span className="font-semibold text-[#292A27]">{summary.stats?.total_joiners ?? 0}</span></div>
                  <div className="flex justify-between"><span className="text-slate-500">Overall Completion</span><span className="font-semibold text-teal-700">{summary.stats?.overall_completion ?? 0}%</span></div>
                  <div className="flex justify-between"><span className="text-slate-500">Health Alerts</span><span className="text-amber-700 font-medium">{summary.health_alerts?.length ?? 0}</span></div>
                  <div className="flex justify-between"><span className="text-slate-500">Feedback</span><span className="text-teal-700">Anonymised</span></div>
                  <div className="pt-2 border-t border-slate-100 space-y-1">
                    {(summary.department_analytics || []).map((d) => (
                      <div key={d.department} className="flex justify-between text-[11px]">
                        <span className="text-slate-700">{d.department}</span>
                        <span className="font-medium text-[#292A27]">{d.avg_completion}%</span>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </CardBody>
          </Card>

          <Card>
            <CardHeader icon={History} iconTone="slate" title="Conversation History" subtitle="Persisted strictly under your account." />
            <CardBody className="space-y-1.5 py-3">
              {(ctxData?.conversations || []).length === 0 ? (
                <p className="text-xs text-slate-400">No conversations saved yet.</p>
              ) : (
                ctxData.conversations.map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => openConversation(c.id)}
                    className={`w-full rounded-lg border px-3 py-2 text-left text-xs transition-colors cursor-pointer ${
                      conversationId === c.id
                        ? 'border-violet-200 bg-violet-50 text-violet-900 font-medium'
                        : 'border-slate-100 bg-slate-50/70 text-slate-700 hover:bg-slate-100'
                    }`}
                  >
                    <p className="truncate">{c.title}</p>
                    <p className="text-[10px] text-slate-400 mt-0.5">{c.message_count} messages</p>
                  </button>
                ))
              )}
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  )
}
