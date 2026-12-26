import { useCallback, useMemo, useState } from 'react'
import { BookOpen, Search, Clock, CheckCircle2, AlertCircle, X, ShieldCheck } from 'lucide-react'
import { employeeService } from '../../services/employeeService'
import { useEmployeeData } from '../../hooks/useEmployeeData'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { ProgressBar } from '../../components/ui/ProgressBar'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function LearningCentrePage() {
  const fetcher = useCallback((id) => employeeService.getResources(id), [])
  const { data: resources, loading, error, refetch, activeEmployeeId } = useEmployeeData(fetcher)
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')
  const [activeResource, setActiveResource] = useState(null)
  const [selectedOption, setSelectedOption] = useState(null)
  const [feedback, setFeedback] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  const list = useMemo(() => resources || [], [resources])
  const categories = useMemo(
    () => ['all', ...Array.from(new Set(list.map((r) => r.category)))],
    [list],
  )

  const filtered = useMemo(() => {
    return list.filter((r) => {
      if (category !== 'all' && r.category !== category) return false
      if (statusFilter !== 'all' && r.progress_status !== statusFilter) return false
      if (search.trim()) {
        const needle = search.toLowerCase()
        if (!`${r.title} ${r.summary || ''} ${r.category}`.toLowerCase().includes(needle)) {
          return false
        }
      }
      return true
    })
  }, [list, category, statusFilter, search])

  const completedCount = list.filter((r) => r.progress_status === 'completed').length
  const progressPct = list.length ? Math.round((completedCount / list.length) * 100) : 0

  const handleOpenResource = async (res) => {
    setActiveResource(res)
    setSelectedOption(null)
    setFeedback(null)
    if (res.progress_status === 'not_started') {
      try {
        await employeeService.openResource(activeEmployeeId, res.id)
        setActiveResource({ ...res, progress_status: 'in_progress' })
        refetch()
      } catch {
        // Keep resource readable even if progress ping fails
      }
    }
  }

  const handleComplete = async () => {
    if (!activeResource) return
    setSubmitting(true)
    setFeedback(null)
    try {
      const res = await employeeService.completeResource(
        activeEmployeeId,
        activeResource.id,
        selectedOption,
      )
      setFeedback({
        type: res.progress_status === 'completed' ? 'success' : 'warning',
        text: res.message,
      })
      if (res.progress_status === 'completed') {
        setActiveResource({ ...activeResource, progress_status: 'completed', knowledge_check_passed: true })
        refetch()
      }
    } catch (err) {
      setFeedback({ type: 'error', text: err?.message || 'Could not complete module.' })
    } finally {
      setSubmitting(false)
    }
  }

  if (loading && !resources) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-64 w-full rounded-xl" />
      </div>
    )
  }

  if (error) {
    return (
      <Card>
        <CardBody>
          <EmptyState icon={AlertCircle} title="Could not load learning library" description={error} action={<Button variant="primary" size="sm" onClick={refetch}>Retry</Button>} />
        </CardBody>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Learning & Knowledge Centre"
        subtitle="Approved company policies, POSH training, and role-specific modules. Opening a resource starts progress — completion requires completing the knowledge check."
        badge={`${completedCount}/${list.length} Completed`}
        badgeVariant="teal"
      />

      <Card>
        <CardBody className="space-y-4">
          <ProgressBar value={progressPct} tone="teal" height="h-2" label="Overall Learning Completion" />
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search policies, POSH, role guides…"
                className="h-9 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] pl-9 pr-3 text-xs text-[#292A27] focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
              />
            </div>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-xs text-[#292A27]"
            >
              {categories.map((c) => (
                <option key={c} value={c}>{c === 'all' ? 'All Categories' : c}</option>
              ))}
            </select>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-xs text-[#292A27]"
            >
              <option value="all">All Statuses</option>
              <option value="not_started">Not Started</option>
              <option value="in_progress">In Progress</option>
              <option value="completed">Completed</option>
            </select>
          </div>
        </CardBody>
      </Card>

      {filtered.length === 0 ? (
        <Card>
          <CardBody>
            <EmptyState icon={BookOpen} title="No matching resources" description="Try clearing your search or category filter." />
          </CardBody>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((res) => (
            <Card key={res.id} interactive className="flex flex-col">
              <CardBody className="flex flex-1 flex-col justify-between gap-4">
                <div className="space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <Badge variant="neutral">{res.category}</Badge>
                    <Badge
                      variant={
                        res.progress_status === 'completed'
                          ? 'teal'
                          : res.progress_status === 'in_progress'
                            ? 'blue'
                            : 'neutral'
                      }
                    >
                      {res.progress_status === 'completed'
                        ? 'COMPLETED'
                        : res.progress_status === 'in_progress'
                          ? 'IN PROGRESS'
                          : 'NOT STARTED'}
                    </Badge>
                  </div>
                  <h3 className="text-sm font-semibold text-[#292A27] leading-snug">{res.title}</h3>
                  <p className="text-xs text-slate-500 leading-relaxed line-clamp-3">{res.summary}</p>
                </div>

                <div className="space-y-3 pt-2 border-t border-slate-100">
                  <div className="flex items-center justify-between text-[11px] text-slate-500">
                    <span className="inline-flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5" />
                      {res.duration_minutes} min
                    </span>
                    {res.is_mandatory && (
                      <span className="inline-flex items-center gap-1 text-amber-700 font-medium">
                        <ShieldCheck className="h-3.5 w-3.5" />
                        Mandatory
                      </span>
                    )}
                  </div>
                  <Button
                    variant={res.progress_status === 'completed' ? 'secondary' : 'accent'}
                    size="sm"
                    className="w-full"
                    onClick={() => handleOpenResource(res)}
                  >
                    {res.progress_status === 'completed' ? 'Review Resource' : 'Open Resource'}
                  </Button>
                </div>
              </CardBody>
            </Card>
          ))}
        </div>
      )}

      {/* Resource detail modal */}
      {activeResource && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-[1px]">
          <div className="w-full max-w-2xl max-h-[88vh] overflow-y-auto rounded-2xl border border-slate-200 bg-[#FBFAF6] shadow-xl">
            <div className="flex items-start justify-between gap-4 border-b border-slate-100 px-6 py-4">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <Badge variant="neutral">{activeResource.category}</Badge>
                  <Badge variant={activeResource.progress_status === 'completed' ? 'teal' : 'blue'}>
                    {activeResource.progress_status.replace('_', ' ').toUpperCase()}
                  </Badge>
                </div>
                <h2 className="text-base font-bold text-[#292A27]">{activeResource.title}</h2>
              </div>
              <button
                type="button"
                onClick={() => setActiveResource(null)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 cursor-pointer"
                aria-label="Close"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="px-6 py-5 space-y-5">
              <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-line">
                {activeResource.content}
              </p>

              {activeResource.knowledge_check_question && (
                <div className="rounded-xl border border-violet-100 bg-violet-50/50 p-4 space-y-3">
                  <p className="text-xs font-semibold uppercase tracking-wider text-violet-700">
                    Knowledge Check (required to mark complete)
                  </p>
                  <p className="text-sm font-medium text-[#292A27]">
                    {activeResource.knowledge_check_question}
                  </p>
                  <div className="space-y-2">
                    {activeResource.knowledge_check_options.map((opt, idx) => (
                      <label
                        key={idx}
                        className={`flex items-center gap-2.5 rounded-lg border px-3 py-2 text-xs cursor-pointer transition-colors ${
                          selectedOption === idx
                            ? 'border-violet-400 bg-[#FBFAF6] text-[#292A27]'
                            : 'border-slate-200 bg-[#FBFAF6]/70 text-slate-600 hover:bg-[#FBFAF6]'
                        }`}
                      >
                        <input
                          type="radio"
                          name="knowledge-check"
                          checked={selectedOption === idx}
                          onChange={() => setSelectedOption(idx)}
                          className="accent-violet-600"
                        />
                        <span>{opt}</span>
                      </label>
                    ))}
                  </div>
                </div>
              )}

              {feedback && (
                <div
                  className={`rounded-lg border px-3.5 py-2.5 text-xs font-medium ${
                    feedback.type === 'success'
                      ? 'border-teal-200 bg-teal-50 text-teal-900'
                      : feedback.type === 'warning'
                        ? 'border-amber-200 bg-amber-50 text-amber-900'
                        : 'border-rose-200 bg-rose-50 text-rose-900'
                  }`}
                >
                  {feedback.text}
                </div>
              )}

              <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100">
                <Button variant="secondary" size="sm" onClick={() => setActiveResource(null)}>
                  Close
                </Button>
                {activeResource.progress_status !== 'completed' ? (
                  <Button variant="primary" size="sm" disabled={submitting} onClick={handleComplete}>
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    {submitting ? 'Submitting…' : 'Submit & Complete'}
                  </Button>
                ) : (
                  <Badge variant="teal">Completed</Badge>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
