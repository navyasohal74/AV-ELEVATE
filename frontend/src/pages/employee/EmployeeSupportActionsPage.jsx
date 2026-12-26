import { useCallback, useEffect, useState } from 'react'
import { ShieldCheck, CheckCircle2, Clock, AlertCircle } from 'lucide-react'
import { interventionService } from '../../services/interventionService'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function EmployeeSupportActionsPage() {
  const [actions, setActions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await interventionService.getEmployeeActions()
      setActions(res.support_actions || [])
    } catch (err) {
      setError(err?.message || 'Unable to load support actions.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  if (loading) return <Skeleton className="h-64 w-full rounded-xl" />
  if (error) return <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load support actions" description={error} action={<Button variant="primary" size="sm" onClick={load}>Retry</Button>} /></CardBody></Card>

  return (
    <div className="space-y-6">
      <SectionHeader
        title="My Planned Support Actions"
        subtitle="Approved onboarding check-ins, shadowing sessions, and learning support planned for you. Internal manager/HR deliberations are never shown here."
        badge={`${actions.length} Action${actions.length === 1 ? '' : 's'}`}
        badgeVariant="teal"
      />

      {actions.length === 0 ? (
        <Card>
          <CardBody>
            <EmptyState
              icon={ShieldCheck}
              title="No approved support actions yet"
              description="Whenever your manager or HR approves a check-in, shadowing session, or learning support plan for you, it will appear here."
            />
          </CardBody>
        </Card>
      ) : (
        <div className="space-y-3">
          {actions.map((a) => (
            <Card key={a.id}>
              <CardBody className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    {a.status === 'resolved' ? (
                      <CheckCircle2 className="h-4 w-4 text-teal-600" />
                    ) : (
                      <Clock className="h-4 w-4 text-blue-600" />
                    )}
                    <h3 className="text-sm font-semibold text-[#292A27]">{a.title}</h3>
                    <Badge variant={a.status === 'resolved' ? 'teal' : 'blue'}>{a.status.toUpperCase()}</Badge>
                  </div>
                  <p className="text-xs text-slate-600 pl-6">{a.action_summary}</p>
                  <p className="text-[11px] text-slate-400 pl-6">
                    Support owner: {a.owner_name || 'Onboarding Team'} · Updated {new Date(a.updated_at).toLocaleDateString()}
                  </p>
                </div>
              </CardBody>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
