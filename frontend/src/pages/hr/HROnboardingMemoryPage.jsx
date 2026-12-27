import { useCallback, useEffect, useState } from 'react'
import { BrainCircuit, ShieldCheck, RefreshCw, Sparkles, AlertCircle, Lock } from 'lucide-react'
import { interventionService } from '../../services/interventionService'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { MetricCard } from '../../components/ui/MetricCard'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

const PATTERN_BADGE = {
  verified_recurring: { label: 'Recurring', variant: 'teal' },
  emerging_limited: { label: 'Emerging', variant: 'amber' },
  ai_recommendation: { label: 'Suggested', variant: 'violet' },
}

export function HROnboardingMemoryPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [refreshing, setRefreshing] = useState(false)
  const [notice, setNotice] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setData(await interventionService.getHrMemory())
    } catch (err) {
      setError(err?.message || 'Unable to load Onboarding Memory.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const handleRefresh = async (useGemini) => {
    setRefreshing(true)
    setNotice(null)
    try {
      const updated = await interventionService.refreshHrMemory(useGemini)
      setData(updated)
      setNotice(
        useGemini
          ? 'Insights updated with new recommendations.'
          : 'Insights refreshed.',
      )
    } catch (err) {
      setNotice(err?.message || 'Refresh failed.')
    } finally {
      setRefreshing(false)
    }
  }

  if (loading && !data) return <Skeleton className="h-80 w-full rounded-xl" />
  if (error) return <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load Onboarding Memory" description={error} /></CardBody></Card>

  const { department_comparisons, themes } = data
  const suppressedDeptCount = (department_comparisons || []).filter((d) => d.suppressed).length

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Onboarding Memory"
        actions={
          <>
            <Button variant="secondary" size="sm" disabled={refreshing} onClick={() => handleRefresh(false)}>
              <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
              Refresh Insights
            </Button>
            <Button variant="subtleViolet" size="sm" disabled={refreshing} onClick={() => handleRefresh(true)}>
              <Sparkles className="h-3.5 w-3.5" />
              Get Recommendations
            </Button>
          </>
        }
      />

      {notice && <div className="rounded-xl border border-blue-200 bg-blue-50 px-4 py-3 text-xs font-medium text-blue-900">{notice}</div>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Total Themes" value={data.total_themes} icon={BrainCircuit} tone="violet" />
        <MetricCard label="Recurring Themes" value={data.verified_recurring_count} icon={ShieldCheck} tone="teal" />
        <MetricCard label="Emerging Patterns" value={data.emerging_count} icon={AlertCircle} tone="amber" />
        <MetricCard label="Hidden Small Groups" value={suppressedDeptCount} icon={Lock} tone="slate" />
      </div>

      {/* Department Comparison with Small-Cohort Suppression */}
      <Card>
        <CardHeader icon={Lock} iconTone="teal" title="Department Comparisons" />
        <CardBody className="grid grid-cols-1 gap-4 md:grid-cols-3">
          {department_comparisons.map((d) => (
            <div key={d.department} className={`rounded-xl border p-4 space-y-1.5 ${d.suppressed ? 'border-slate-200 bg-slate-50' : 'border-teal-100 bg-teal-50/40'}`}>
              <div className="flex items-center justify-between">
                <span className="text-sm font-semibold text-[#292A27]">{d.department}</span>
                <Badge variant={d.suppressed ? 'neutral' : 'teal'}>{d.cohort_size} joiner{d.cohort_size === 1 ? '' : 's'}</Badge>
              </div>
              <p className="font-sans text-2xl font-bold text-[#292A27]">
                {d.suppressed ? 'Hidden' : `${d.avg_progress}%`}
              </p>
              <p className="text-[11px] text-slate-500">{d.suppressed ? 'Not shown for privacy' : d.note}</p>
            </div>
          ))}
        </CardBody>
      </Card>

      {/* Recurring Memory Themes */}
      <div className="space-y-4">
        {themes.map((t) => {
          const pat = PATTERN_BADGE[t.pattern_type] || PATTERN_BADGE.emerging_limited
          return (
            <Card key={t.id}>
              <CardBody className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant={pat.variant}>{pat.label}</Badge>
                    <Badge variant="neutral">{t.source_category.toUpperCase()}</Badge>
                    <Badge variant="blue">{t.confidence_level.charAt(0).toUpperCase() + t.confidence_level.slice(1)} confidence</Badge>
                    {t.suppressed_small_cohort && <Badge variant="amber"><Lock className="h-2.5 w-2.5" />Limited Data</Badge>}
                  </div>
                  <span className="text-xs font-semibold text-slate-500">{t.occurrence_count} record{t.occurrence_count === 1 ? '' : 's'}</span>
                </div>
                <h3 className="text-sm font-bold text-[#292A27]">{t.theme_title}</h3>
                <p className="text-xs text-slate-600">{t.description}</p>
                <div className="rounded-lg bg-violet-50/50 border border-violet-100 p-3 text-xs text-violet-950">
                  <strong>Recommended Action: </strong>{t.recommended_improvement}
                </div>
                {t.evidence?.length > 0 && (
                  <p className="text-[11px] text-slate-500">Based on: {t.evidence.join(' · ')}</p>
                )}
              </CardBody>
            </Card>
          )
        })}
      </div>
    </div>
  )
}
