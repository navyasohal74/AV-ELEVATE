import { useCallback, useState } from 'react'
import { Users, Mail, CalendarPlus, Eye, AlertCircle, CheckCircle2 } from 'lucide-react'
import { employeeService } from '../../services/employeeService'
import { useEmployeeData } from '../../hooks/useEmployeeData'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function PeopleConnectionsPage() {
  const fetcher = useCallback((id) => employeeService.getPeople(id), [])
  const { data, loading, error, refetch, activeEmployeeId } = useEmployeeData(fetcher)
  const [form, setForm] = useState(null)
  const [preferredDate, setPreferredDate] = useState('')
  const [note, setNote] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [notice, setNotice] = useState(null)

  const handleSubmitIntro = async (e) => {
    e.preventDefault()
    if (!form) return
    setSubmitting(true)
    setNotice(null)
    try {
      await employeeService.requestIntroduction(activeEmployeeId, {
        contact_name: form.full_name,
        contact_role: form.designation,
        contact_email: form.email || null,
        relation_type: form.relation_type || 'team',
        preferred_date: preferredDate || null,
        note: note.trim() || null,
      })
      setNotice({ type: 'success', text: `Introduction request saved for ${form.full_name}.` })
      setForm(null)
      setPreferredDate('')
      setNote('')
      refetch()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Unable to save request.' })
    } finally {
      setSubmitting(false)
    }
  }

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-56 w-full rounded-xl" />
      </div>
    )
  }

  if (error) {
    return (
      <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load people directory" description={error} action={<Button variant="primary" size="sm" onClick={refetch}>Retry</Button>} /></CardBody></Card>
    )
  }

  if (!data) return null

  return (
    <div className="space-y-6">
      <SectionHeader
        title="People Connections"
        subtitle={`Your reporting manager, assigned buddy, ${data.department} colleagues, and role-shadowing contacts.`}
        badge={data.department}
        badgeVariant="teal"
      />

      {notice && (
        <div className={`rounded-xl border px-4 py-3 text-xs font-medium ${notice.type === 'success' ? 'border-teal-200 bg-teal-50 text-teal-900' : 'border-rose-200 bg-rose-50 text-rose-900'}`}>
          {notice.text}
        </div>
      )}

      {/* Primary support circle */}
      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        {data.manager && (
          <Card>
            <CardHeader icon={Users} iconTone="blue" title="Reporting Manager" subtitle="Role alignment, expectations, and milestone reviews." />
            <CardBody className="flex items-start justify-between gap-3">
              <div className="space-y-1">
                <p className="text-base font-bold text-[#292A27]">{data.manager.full_name}</p>
                <p className="text-xs text-slate-600">{data.manager.designation} · {data.manager.department}</p>
                <p className="inline-flex items-center gap-1.5 text-xs text-blue-600"><Mail className="h-3.5 w-3.5" />{data.manager.email}</p>
              </div>
              <Button variant="secondary" size="sm" onClick={() => setForm({ ...data.manager, relation_type: 'manager' })}>
                <CalendarPlus className="h-3.5 w-3.5" />
                Request 1:1
              </Button>
            </CardBody>
          </Card>
        )}

        {data.buddy && (
          <Card>
            <CardHeader
              icon={Users}
              iconTone="teal"
              title="Assigned Onboarding Buddy"
              subtitle="Go-to peer for day-to-day questions and culture tips."
              action={<Badge variant={data.buddy_intro_status === 'completed' ? 'teal' : 'amber'}>Intro: {data.buddy_intro_status}</Badge>}
            />
            <CardBody className="flex items-start justify-between gap-3">
              <div className="space-y-1">
                <p className="text-base font-bold text-[#292A27]">{data.buddy.full_name}</p>
                <p className="text-xs text-slate-600">{data.buddy.designation} · {data.buddy.department}</p>
                <p className="inline-flex items-center gap-1.5 text-xs text-teal-700"><Mail className="h-3.5 w-3.5" />{data.buddy.email}</p>
              </div>
              <Button variant="secondary" size="sm" onClick={() => setForm({ ...data.buddy, relation_type: 'buddy' })}>
                <CalendarPlus className="h-3.5 w-3.5" />
                Schedule Chat
              </Button>
            </CardBody>
          </Card>
        )}
      </div>

      {/* Team & shadowing */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader icon={Users} iconTone="slate" title={`${data.department} Team Members`} subtitle="Connect with peers in your department." />
          <CardBody className="divide-y divide-slate-100 py-2">
            {data.team_members.map((member) => (
              <div key={member.id} className="flex items-center justify-between gap-3 py-3">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium text-[#292A27] truncate">{member.full_name}</span>
                    {member.relation_type && member.relation_type !== 'team' && (
                      <Badge variant="neutral">{member.relation_type}</Badge>
                    )}
                  </div>
                  <p className="text-xs text-slate-500 truncate">{member.designation} · {member.email}</p>
                </div>
                <Button variant="ghost" size="sm" onClick={() => setForm({ ...member, relation_type: 'team' })}>
                  Intro
                </Button>
              </div>
            ))}
          </CardBody>
        </Card>

        <Card>
          <CardHeader icon={Eye} iconTone="violet" title="Role-Shadowing Contacts" subtitle="Practical observation sessions across workflows." />
          <CardBody className="divide-y divide-slate-100 py-2">
            {data.shadowing_contacts.map((s) => (
              <div key={s.id} className="flex items-start justify-between gap-3 py-3">
                <div className="space-y-0.5 min-w-0">
                  <p className="text-sm font-medium text-[#292A27]">{s.topic}</p>
                  <p className="text-xs text-slate-500">Mentor: {s.mentor_name} · {s.scheduled_date || 'Date TBD'}</p>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <Badge variant={s.status === 'completed' ? 'teal' : s.status === 'in_progress' ? 'blue' : 'neutral'}>
                    {s.status.replace('_', ' ').toUpperCase()}
                  </Badge>
                  {s.status !== 'completed' && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() =>
                        setForm({
                          full_name: s.mentor_name,
                          designation: `Shadowing: ${s.topic}`,
                          email: '',
                          relation_type: 'shadowing',
                        })
                      }
                    >
                      Schedule
                    </Button>
                  )}
                </div>
              </div>
            ))}
          </CardBody>
        </Card>
      </div>

      {/* Introduction requests log */}
      <Card>
        <CardHeader icon={CheckCircle2} iconTone="blue" title="Introduction & Meeting Requests" subtitle="Persisted requests and upcoming onboarding conversations." />
        <CardBody className="divide-y divide-slate-100 py-2">
          {data.introduction_requests.length === 0 ? (
            <EmptyState compact icon={CalendarPlus} title="No introduction requests yet" description="Use any Request button above to schedule an onboarding intro." />
          ) : (
            data.introduction_requests.map((req) => (
              <div key={req.id} className="flex items-center justify-between gap-3 py-3 text-xs">
                <div>
                  <span className="font-semibold text-[#292A27]">{req.contact_name}</span>
                  <span className="text-slate-500"> · {req.contact_role}</span>
                  {req.note && <p className="mt-0.5 text-slate-500">{req.note}</p>}
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  {req.preferred_date && <span className="text-slate-500">{req.preferred_date}</span>}
                  <Badge variant={req.status === 'completed' ? 'teal' : 'blue'}>{req.status.toUpperCase()}</Badge>
                </div>
              </div>
            ))
          )}
        </CardBody>
      </Card>

      {/* Schedule modal */}
      {form && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40">
          <form onSubmit={handleSubmitIntro} className="w-full max-w-md rounded-2xl border border-slate-200 bg-[#FBFAF6] p-6 shadow-xl space-y-4">
            <div>
              <h2 className="text-base font-bold text-[#292A27]">Schedule Introduction</h2>
              <p className="text-xs text-slate-500 mt-0.5">{form.full_name} · {form.designation}</p>
            </div>
            <div className="space-y-1">
              <label className="text-xs font-medium text-slate-700">Preferred Date</label>
              <input
                type="date"
                value={preferredDate}
                onChange={(e) => setPreferredDate(e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-200 px-3 text-xs"
              />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-medium text-slate-700">Agenda / Note</label>
              <textarea
                rows={3}
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Topics you'd like to discuss…"
                className="w-full rounded-lg border border-slate-200 p-3 text-xs"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" size="sm" onClick={() => setForm(null)}>Cancel</Button>
              <Button variant="primary" size="sm" type="submit" disabled={submitting}>
                {submitting ? 'Saving…' : 'Send Request'}
              </Button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
