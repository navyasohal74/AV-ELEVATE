import { useCallback, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { BellRing, CheckCircle2, AlertCircle, ArrowRight } from 'lucide-react'
import { managerService } from '../../services/managerService'
import { useManagerData } from '../../hooks/useManagerData'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function ManagerNudgesPage() {
  const navigate = useNavigate()
  const fetcher = useCallback((id) => managerService.getOverview(id), [])
  const { data, loading, error, refetch, activeManagerId } = useManagerData(fetcher)
  const [updatingId, setUpdatingId] = useState(null)

  const handleUpdate = async (nudgeId, status) => {
    setUpdatingId(nudgeId)
    try {
      await managerService.updateNudgeStatus(activeManagerId, nudgeId, status)
      refetch()
    } finally {
      setUpdatingId(null)
    }
  }

  if (loading && !data) return <Skeleton className="h-64 w-full rounded-xl" />
  if (error) return <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load smart nudges" description={error} /></CardBody></Card>

  const nudges = data?.nudges || []

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Manager Smart Nudges"
        subtitle="Rule-based friction signals attributing responsibility accurately to employee, manager, or HR. Automated detection engine expands in Phase 6."
        badge={`${nudges.filter((n) => n.status === 'open').length} Open`}
        badgeVariant="amber"
      />

      {nudges.length === 0 ? (
        <Card><CardBody><EmptyState icon={CheckCircle2} title="No nudges for your team" description="All onboarding checkpoints are currently clear." /></CardBody></Card>
      ) : (
        <div className="space-y-4">
          {nudges.map((n) => (
            <Card key={n.id}>
              <CardBody className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <BellRing className={`h-4 w-4 ${n.severity === 'high' ? 'text-rose-600' : 'text-amber-600'}`} />
                    <h3 className="text-sm font-semibold text-[#0F172A]">{n.title}</h3>
                    <Badge variant={n.severity === 'high' ? 'rose' : n.severity === 'medium' ? 'amber' : 'neutral'}>
                      {n.severity.toUpperCase()}
                    </Badge>
                    <Badge variant="violet">Responsible: {n.owner_type.toUpperCase()} ({n.responsible_owner_name || 'TBD'})</Badge>
                    <Badge variant={n.status === 'resolved' ? 'teal' : 'blue'}>{n.status.toUpperCase()}</Badge>
                  </div>
                  <p className="text-xs text-slate-600 leading-relaxed">{n.message}</p>
                  <button
                    type="button"
                    onClick={() => navigate(`/manager/team/${n.employee_id}`)}
                    className="inline-flex items-center gap-1 text-xs font-medium text-violet-700 hover:underline cursor-pointer"
                  >
                    Open {n.employee_name}&apos;s journey <ArrowRight className="h-3 w-3" />
                  </button>
                </div>

                {n.status !== 'resolved' && (
                  <div className="flex items-center gap-2 shrink-0">
                    {n.status === 'open' && (
                      <Button variant="secondary" size="sm" disabled={updatingId === n.id} onClick={() => handleUpdate(n.id, 'acknowledged')}>
                        Acknowledge
                      </Button>
                    )}
                    <Button variant="primary" size="sm" disabled={updatingId === n.id} onClick={() => handleUpdate(n.id, 'resolved')}>
                      Mark Resolved
                    </Button>
                  </div>
                )}
              </CardBody>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
