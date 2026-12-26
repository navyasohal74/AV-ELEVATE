import { useCallback, useEffect, useState } from 'react'
import { MessageSquareHeart, ShieldCheck, CheckCircle2, Award, AlertCircle } from 'lucide-react'
import { employeeService } from '../../services/employeeService'
import { useRole } from '../../context/RoleContext'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

function RatingPicker({ label, value, onChange }) {
  return (
    <div className="space-y-1.5">
      <label className="text-xs font-medium text-slate-700">{label}</label>
      <div className="flex items-center gap-1.5">
        {[1, 2, 3, 4, 5].map((n) => (
          <button
            key={n}
            type="button"
            onClick={() => onChange(n)}
            className={`h-9 w-9 rounded-lg border text-xs font-semibold transition-colors cursor-pointer ${
              value === n
                ? 'border-blue-600 bg-blue-600 text-[#FBFAF6]'
                : 'border-slate-200 bg-[#FBFAF6] text-slate-600 hover:bg-slate-50'
            }`}
          >
            {n}
          </button>
        ))}
        <span className="ml-2 text-[11px] text-slate-400">1 = Low · 5 = Excellent</span>
      </div>
    </div>
  )
}

export function FeedbackSurveysPage() {
  const { activeEmployeeId } = useRole()
  const [feedbackData, setFeedbackData] = useState(null)
  const [surveysData, setSurveysData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('feedback') // feedback | surveys

  const [selectedType, setSelectedType] = useState('general')
  const [satisfaction, setSatisfaction] = useState(4)
  const [clarity, setClarity] = useState(4)
  const [comment, setComment] = useState('')
  const [responses, setResponses] = useState({})
  const [submitting, setSubmitting] = useState(false)
  const [notice, setNotice] = useState(null)

  const loadAll = useCallback(async () => {
    if (!activeEmployeeId) return
    setLoading(true)
    setError(null)
    try {
      const [fb, sv] = await Promise.all([
        employeeService.getFeedbackForms(activeEmployeeId),
        employeeService.getSurveys(activeEmployeeId),
      ])
      setFeedbackData(fb)
      setSurveysData(sv)
    } catch (err) {
      setError(err?.message || 'Unable to load feedback and surveys.')
    } finally {
      setLoading(false)
    }
  }, [activeEmployeeId])

  useEffect(() => {
    loadAll()
  }, [loadAll])

  const handleFeedbackSubmit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    setNotice(null)
    try {
      await employeeService.submitFeedback(activeEmployeeId, {
        feedback_type: selectedType,
        satisfaction_score: satisfaction,
        clarity_score: clarity,
        comment: comment.trim() || null,
        responses,
      })
      setNotice({ type: 'success', text: 'Feedback submitted confidentially. Thank you for helping improve onboarding.' })
      setComment('')
      setResponses({})
      await loadAll()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Failed to submit feedback.' })
    } finally {
      setSubmitting(false)
    }
  }

  const handleSurveySubmit = async (surveyStage) => {
    setSubmitting(true)
    setNotice(null)
    try {
      await employeeService.submitSurvey(activeEmployeeId, surveyStage, {
        satisfaction_score: satisfaction,
        clarity_score: clarity,
        comment: comment.trim() || null,
        responses,
      })
      setNotice({ type: 'success', text: `${surveyStage === 'survey_30' ? '30-Day' : '90-Day'} experience survey submitted securely.` })
      setComment('')
      setResponses({})
      await loadAll()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Failed to submit survey.' })
    } finally {
      setSubmitting(false)
    }
  }

  if (loading && !feedbackData) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-64 w-full rounded-xl" />
      </div>
    )
  }

  if (error) {
    return (
      <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load feedback" description={error} action={<Button variant="primary" size="sm" onClick={loadAll}>Retry</Button>} /></CardBody></Card>
    )
  }

  const activeForm = feedbackData?.forms?.find((f) => f.feedback_type === selectedType)

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Feedback & Experience Surveys"
        subtitle="Share confidential feedback across onboarding touchpoints and complete your 30-day & 90-day experience surveys."
        badge="Confidential"
        badgeVariant="teal"
      />

      <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-[#FBFAF6] p-1 w-fit">
        <button
          type="button"
          onClick={() => setActiveTab('feedback')}
          className={`rounded-md px-3.5 py-1.5 text-xs font-medium cursor-pointer ${
            activeTab === 'feedback' ? 'bg-[#292A27] text-[#FBFAF6]' : 'text-slate-600 hover:text-[#292A27]'
          }`}
        >
          Ongoing Feedback (4 forms)
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('surveys')}
          className={`rounded-md px-3.5 py-1.5 text-xs font-medium cursor-pointer ${
            activeTab === 'surveys' ? 'bg-[#292A27] text-[#FBFAF6]' : 'text-slate-600 hover:text-[#292A27]'
          }`}
        >
          30-Day &amp; 90-Day Surveys
        </button>
      </div>

      {notice && (
        <div className={`flex items-center gap-2 rounded-xl border px-4 py-3 text-xs font-medium ${notice.type === 'success' ? 'border-teal-200 bg-teal-50 text-teal-900' : 'border-rose-200 bg-rose-50 text-rose-900'}`}>
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {notice.text}
        </div>
      )}

      {activeTab === 'feedback' ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <CardHeader
              icon={MessageSquareHeart}
              iconTone="blue"
              title="Submit Feedback"
              subtitle="Responses are stored confidentially and aggregated anonymously into Onboarding Memory."
            />
            <CardBody>
              <form onSubmit={handleFeedbackSubmit} className="space-y-5">
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                  {(feedbackData?.forms || []).map((f) => (
                    <button
                      key={f.feedback_type}
                      type="button"
                      onClick={() => {
                        setSelectedType(f.feedback_type)
                        setResponses({})
                      }}
                      className={`rounded-lg border px-3 py-2 text-left text-xs font-medium cursor-pointer transition-colors ${
                        selectedType === f.feedback_type
                          ? 'border-blue-500 bg-blue-50 text-blue-800'
                          : 'border-slate-200 bg-[#FBFAF6] text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      {f.feedback_type.charAt(0).toUpperCase() + f.feedback_type.slice(1)}
                    </button>
                  ))}
                </div>

                {activeForm && (
                  <p className="text-xs text-slate-500">{activeForm.description}</p>
                )}

                <RatingPicker label="Overall satisfaction with this experience" value={satisfaction} onChange={setSatisfaction} />
                <RatingPicker label="Clarity & usefulness of guidance provided" value={clarity} onChange={setClarity} />

                {activeForm?.questions?.map((q) => (
                  <div key={q.key} className="space-y-1">
                    <label className="text-xs font-medium text-slate-700">{q.label}</label>
                    {q.type === 'select' ? (
                      <select
                        value={responses[q.key] || ''}
                        onChange={(e) => setResponses((prev) => ({ ...prev, [q.key]: e.target.value }))}
                        className="h-9 w-full rounded-lg border border-slate-200 px-3 text-xs bg-[#FBFAF6]"
                      >
                        <option value="">Select an option…</option>
                        {q.options.map((opt) => (
                          <option key={opt} value={opt}>{opt}</option>
                        ))}
                      </select>
                    ) : (
                      <input
                        type="text"
                        value={responses[q.key] || ''}
                        onChange={(e) => setResponses((prev) => ({ ...prev, [q.key]: e.target.value }))}
                        placeholder="Share a brief response…"
                        className="h-9 w-full rounded-lg border border-slate-200 px-3 text-xs"
                      />
                    )}
                  </div>
                ))}

                <div className="space-y-1">
                  <label className="text-xs font-medium text-slate-700">Additional comments (optional)</label>
                  <textarea
                    rows={3}
                    value={comment}
                    onChange={(e) => setComment(e.target.value)}
                    placeholder="What went well, or what should we improve?"
                    className="w-full rounded-lg border border-slate-200 p-3 text-xs"
                  />
                </div>

                <div className="flex items-center justify-between pt-2">
                  <span className="inline-flex items-center gap-1.5 text-[11px] text-slate-500">
                    <ShieldCheck className="h-3.5 w-3.5 text-teal-600" />
                    Private &amp; access-restricted
                  </span>
                  <Button variant="primary" type="submit" disabled={submitting}>
                    {submitting ? 'Submitting…' : 'Submit Feedback'}
                  </Button>
                </div>
              </form>
            </CardBody>
          </Card>

          <Card>
            <CardHeader icon={CheckCircle2} iconTone="teal" title="Your Submitted History" subtitle="Visible only to you and authorised HR roles." />
            <CardBody className="divide-y divide-slate-100 py-2">
              {(feedbackData?.submissions || []).length === 0 ? (
                <EmptyState compact icon={MessageSquareHeart} title="No feedback submitted yet" description="Your submitted reflections will appear here." />
              ) : (
                feedbackData.submissions.map((item) => (
                  <div key={item.id} className="py-3 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <Badge variant="blue">{item.feedback_type.toUpperCase()}</Badge>
                      <span className="text-[11px] text-slate-400">
                        {new Date(item.submitted_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}
                      </span>
                    </div>
                    <p className="text-xs text-slate-700">Satisfaction: {item.satisfaction_score}/5 · Clarity: {item.clarity_score}/5</p>
                    {item.comment && <p className="text-[11px] text-slate-500 italic">&ldquo;{item.comment}&rdquo;</p>}
                  </div>
                ))
              )}
            </CardBody>
          </Card>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          {(surveysData?.surveys || []).map((survey) => (
            <Card key={survey.survey_stage}>
              <CardHeader
                icon={Award}
                iconTone={survey.completed ? 'teal' : 'violet'}
                title={survey.title}
                subtitle={survey.description}
                action={<Badge variant={survey.completed ? 'teal' : 'amber'}>{survey.completed ? 'COMPLETED' : 'OPEN'}</Badge>}
              />
              <CardBody className="space-y-4">
                {survey.completed ? (
                  <div className="rounded-xl border border-teal-100 bg-teal-50/60 p-4 text-xs text-teal-900 space-y-1">
                    <p className="font-semibold">Thank you for completing this survey.</p>
                    <p>Submitted on {new Date(survey.submitted_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}.</p>
                  </div>
                ) : (
                  <>
                    <RatingPicker label="Overall onboarding satisfaction" value={satisfaction} onChange={setSatisfaction} />
                    <RatingPicker label="Role & expectations clarity" value={clarity} onChange={setClarity} />
                    {survey.questions.map((q) => (
                      <div key={q.key} className="space-y-1">
                        <label className="text-xs font-medium text-slate-700">{q.label}</label>
                        <input
                          type="text"
                          value={responses[q.key] || ''}
                          onChange={(e) => setResponses((prev) => ({ ...prev, [q.key]: e.target.value }))}
                          placeholder="Your perspective…"
                          className="h-9 w-full rounded-lg border border-slate-200 px-3 text-xs"
                        />
                      </div>
                    ))}
                    <Button
                      variant="primary"
                      size="sm"
                      disabled={submitting}
                      onClick={() => handleSurveySubmit(survey.survey_stage)}
                    >
                      {submitting ? 'Submitting…' : `Submit ${survey.title}`}
                    </Button>
                  </>
                )}
              </CardBody>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
