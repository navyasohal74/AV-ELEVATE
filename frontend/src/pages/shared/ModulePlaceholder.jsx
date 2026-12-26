import { useNavigate } from 'react-router-dom'
import { ArrowLeft, Layers } from 'lucide-react'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { SectionHeader } from '../../components/ui/SectionHeader'

export function ModulePlaceholder({ title, description, targetPhase = 'Phase 2', backTo = '/employee' }) {
  const navigate = useNavigate()

  return (
    <div className="space-y-6">
      <SectionHeader
        title={title}
        subtitle={description}
        badge={`Scheduled · ${targetPhase}`}
        badgeVariant="violet"
        actions={
          <Button variant="secondary" size="sm" onClick={() => navigate(backTo)}>
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Overview
          </Button>
        }
      />

      <Card>
        <CardBody className="py-16 flex flex-col items-center justify-center text-center">
          <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-slate-200 bg-slate-50 text-slate-500">
            <Layers className="h-5 w-5" />
          </div>
          <Badge variant="neutral" className="mb-3">
            Phase 1 Route Shell
          </Badge>
          <h2 className="text-base font-semibold text-[#292A27]">{title}</h2>
          <p className="mt-1.5 max-w-md text-xs text-slate-500 leading-relaxed">
            This route and navigation slot are established in Phase 1. Full interactive workflows,
            API integration, and database persistence will be implemented in {targetPhase}.
          </p>
        </CardBody>
      </Card>
    </div>
  )
}
