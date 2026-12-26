import { useCallback, useRef, useState } from 'react'
import { FileText, Upload, Download, CheckCircle2, Clock, AlertCircle, ShieldCheck } from 'lucide-react'
import { employeeService } from '../../services/employeeService'
import { apiClient } from '../../services/apiClient'
import { useEmployeeData } from '../../hooks/useEmployeeData'
import { useRole } from '../../context/RoleContext'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

function formatBytes(bytes) {
  if (!bytes) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function formatDate(iso) {
  if (!iso) return 'Not submitted'
  return new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}

export function DocumentCentrePage() {
  const { triggerEmployeeRefresh } = useRole()
  const fetcher = useCallback((id) => employeeService.getDocuments(id), [])
  const { data: docs, loading, error, refetch, activeEmployeeId } = useEmployeeData(fetcher)
  const [uploadingId, setUploadingId] = useState(null)
  const [notice, setNotice] = useState(null)
  const fileInputs = useRef({})

  const handleFileSelected = async (docId, file) => {
    if (!file) return
    setUploadingId(docId)
    setNotice(null)
    try {
      const updated = await employeeService.uploadDocument(activeEmployeeId, docId, file)
      setNotice({
        type: 'success',
        text: `Uploaded "${updated.original_filename}" (${formatBytes(updated.file_size_bytes)}) for ${updated.title}.`,
      })
      refetch()
      triggerEmployeeRefresh()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'File upload failed.' })
    } finally {
      setUploadingId(null)
      if (fileInputs.current[docId]) fileInputs.current[docId].value = ''
    }
  }

  if (loading && !docs) {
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
          <EmptyState icon={AlertCircle} title="Could not load documents" description={error} action={<Button variant="primary" size="sm" onClick={refetch}>Retry</Button>} />
        </CardBody>
      </Card>
    )
  }

  const list = docs || []
  const verifiedCount = list.filter((d) => d.status === 'verified').length
  const submittedCount = list.filter((d) => d.status === 'submitted').length
  const pendingCount = list.filter((d) => d.status === 'pending').length

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Document Centre"
        subtitle="Upload required joining documents securely. Allowed formats: PDF, PNG, JPG, DOC, DOCX, TXT (max 10 MB)."
        badge="Private Access"
        badgeVariant="blue"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Card><CardBody className="flex items-center justify-between"><div><p className="text-xs text-slate-500">Verified</p><p className="text-2xl font-bold text-[#0F172A]">{verifiedCount}</p></div><CheckCircle2 className="h-5 w-5 text-teal-600" /></CardBody></Card>
        <Card><CardBody className="flex items-center justify-between"><div><p className="text-xs text-slate-500">Submitted</p><p className="text-2xl font-bold text-[#0F172A]">{submittedCount}</p></div><FileText className="h-5 w-5 text-blue-600" /></CardBody></Card>
        <Card><CardBody className="flex items-center justify-between"><div><p className="text-xs text-slate-500">Pending Upload</p><p className="text-2xl font-bold text-[#0F172A]">{pendingCount}</p></div><Clock className="h-5 w-5 text-amber-600" /></CardBody></Card>
      </div>

      {notice && (
        <div className={`rounded-xl border px-4 py-3 text-xs font-medium ${notice.type === 'success' ? 'border-teal-200 bg-teal-50 text-teal-900' : 'border-rose-200 bg-rose-50 text-rose-900'}`}>
          {notice.text}
        </div>
      )}

      <Card>
        <CardHeader
          icon={ShieldCheck}
          iconTone="blue"
          title="Required Joining Documents"
          subtitle="Files are stored securely on the backend and strictly scoped to your employee record."
        />
        <CardBody className="divide-y divide-slate-100 py-2">
          {list.map((doc) => (
            <div key={doc.id} className="flex flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="space-y-1 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <FileText className="h-4 w-4 text-slate-400" />
                  <span className="text-sm font-semibold text-[#0F172A]">{doc.title}</span>
                  <Badge variant={doc.status === 'verified' ? 'teal' : doc.status === 'submitted' ? 'blue' : 'amber'}>
                    {doc.status.toUpperCase()}
                  </Badge>
                  {doc.is_required && <Badge variant="neutral">Required</Badge>}
                </div>
                <p className="text-xs text-slate-500 pl-6">{doc.description}</p>
                <div className="flex flex-wrap items-center gap-x-4 gap-y-1 pl-6 text-[11px] text-slate-500">
                  <span>Submitted: {formatDate(doc.submitted_at)}</span>
                  {doc.original_filename && (
                    <span className="text-blue-700 font-medium">
                      {doc.original_filename} ({formatBytes(doc.file_size_bytes)})
                    </span>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-2 pl-6 sm:pl-0 shrink-0">
                {doc.download_url && (
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={async () => {
                      try {
                        await apiClient.downloadBlob(doc.download_url, doc.original_filename || 'document')
                      } catch (err) {
                        setNotice({ type: 'error', text: err?.message || 'Download failed.' })
                      }
                    }}
                  >
                    <Download className="h-3.5 w-3.5" />
                    Download
                  </Button>
                )}
                <input
                  ref={(el) => (fileInputs.current[doc.id] = el)}
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.doc,.docx,.txt"
                  className="hidden"
                  onChange={(e) => handleFileSelected(doc.id, e.target.files?.[0])}
                />
                <Button
                  variant={doc.status === 'pending' ? 'accent' : 'secondary'}
                  size="sm"
                  disabled={uploadingId === doc.id}
                  onClick={() => fileInputs.current[doc.id]?.click()}
                >
                  <Upload className="h-3.5 w-3.5" />
                  {uploadingId === doc.id ? 'Uploading…' : doc.original_filename ? 'Replace' : 'Upload File'}
                </Button>
              </div>
            </div>
          ))}
        </CardBody>
      </Card>
    </div>
  )
}
