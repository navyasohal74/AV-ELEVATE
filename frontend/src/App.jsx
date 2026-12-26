import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { RoleProvider, useAuth } from './context/RoleContext'
import { ROLES } from './config/navigation'
import { ProtectedRoute } from './components/auth/ProtectedRoute'
import { AppShell } from './components/layout/AppShell'
import { LoginPage } from './pages/auth/LoginPage'
import { NotFoundPage } from './pages/shared/NotFoundPage'

const EmployeeDashboard = lazy(() => import('./pages/employee/EmployeeDashboard').then((m) => ({ default: m.EmployeeDashboard })))
const OnboardingJourneyPage = lazy(() => import('./pages/employee/OnboardingJourneyPage').then((m) => ({ default: m.OnboardingJourneyPage })))
const DocumentCentrePage = lazy(() => import('./pages/employee/DocumentCentrePage').then((m) => ({ default: m.DocumentCentrePage })))
const LearningCentrePage = lazy(() => import('./pages/employee/LearningCentrePage').then((m) => ({ default: m.LearningCentrePage })))
const PeopleConnectionsPage = lazy(() => import('./pages/employee/PeopleConnectionsPage').then((m) => ({ default: m.PeopleConnectionsPage })))
const FeedbackSurveysPage = lazy(() => import('./pages/employee/FeedbackSurveysPage').then((m) => ({ default: m.FeedbackSurveysPage })))
const DevelopmentPage = lazy(() => import('./pages/employee/DevelopmentPage').then((m) => ({ default: m.DevelopmentPage })))
const EmployeeNotificationsPage = lazy(() => import('./pages/employee/EmployeeNotificationsPage').then((m) => ({ default: m.EmployeeNotificationsPage })))
const EmployeeSupportActionsPage = lazy(() => import('./pages/employee/EmployeeSupportActionsPage').then((m) => ({ default: m.EmployeeSupportActionsPage })))
const CopilotPage = lazy(() => import('./pages/employee/CopilotPage').then((m) => ({ default: m.CopilotPage })))
const CopilotWorkspace = lazy(() => import('./components/copilot/CopilotWorkspace').then((m) => ({ default: m.CopilotWorkspace })))

const ManagerDashboard = lazy(() => import('./pages/manager/ManagerDashboard').then((m) => ({ default: m.ManagerDashboard })))
const ManagerTeamPage = lazy(() => import('./pages/manager/ManagerTeamPage').then((m) => ({ default: m.ManagerTeamPage })))
const ManagerEmployeeDetailPage = lazy(() => import('./pages/manager/ManagerEmployeeDetailPage').then((m) => ({ default: m.ManagerEmployeeDetailPage })))
const ManagerNudgesPage = lazy(() => import('./pages/manager/ManagerNudgesPage').then((m) => ({ default: m.ManagerNudgesPage })))
const ManagerApprovalsPage = lazy(() => import('./pages/manager/ManagerApprovalsPage').then((m) => ({ default: m.ManagerApprovalsPage })))

const HRDashboard = lazy(() => import('./pages/hr/HRDashboard').then((m) => ({ default: m.HRDashboard })))
const HREmployeesPage = lazy(() => import('./pages/hr/HREmployeesPage').then((m) => ({ default: m.HREmployeesPage })))
const HREmployeeManagementPage = lazy(() => import('./pages/hr/HREmployeeManagementPage').then((m) => ({ default: m.HREmployeeManagementPage })))
const HRAddEmployeePage = lazy(() => import('./pages/hr/HRAddEmployeePage').then((m) => ({ default: m.HRAddEmployeePage })))
const HREmployeeDetailPage = lazy(() => import('./pages/hr/HREmployeeDetailPage').then((m) => ({ default: m.HREmployeeDetailPage })))
const ActivateAccountPage = lazy(() => import('./pages/auth/ActivateAccountPage').then((m) => ({ default: m.ActivateAccountPage })))
const ResetPasswordPage = lazy(() => import('./pages/auth/ResetPasswordPage').then((m) => ({ default: m.ResetPasswordPage })))
const HRAnalyticsPage = lazy(() => import('./pages/hr/HRAnalyticsPage').then((m) => ({ default: m.HRAnalyticsPage })))
const HRHealthPage = lazy(() => import('./pages/hr/HRHealthPage').then((m) => ({ default: m.HRHealthPage })))
const HRFrictionPage = lazy(() => import('./pages/hr/HRFrictionPage').then((m) => ({ default: m.HRFrictionPage })))
const HRInterventionsPage = lazy(() => import('./pages/hr/HRInterventionsPage').then((m) => ({ default: m.HRInterventionsPage })))
const HROnboardingMemoryPage = lazy(() => import('./pages/hr/HROnboardingMemoryPage').then((m) => ({ default: m.HROnboardingMemoryPage })))

function PageFallback() {
  return (
    <div className="flex min-h-[260px] items-center justify-center">
      <div className="flex items-center gap-2.5 text-sm text-slate-500">
        <span className="h-4 w-4 rounded-full border-2 border-slate-200 border-t-blue-600 animate-spin" />
        <span>Loading workspace…</span>
      </div>
    </div>
  )
}

function RoleHomeRedirect() {
  const { user, isAuthenticated, authLoading } = useAuth()
  if (authLoading) return null
  if (!isAuthenticated || !user) return <Navigate to="/login" replace />
  return <Navigate to={ROLES[user.role]?.defaultPath || '/employee'} replace />
}

export function App() {
  return (
    <RoleProvider>
      <BrowserRouter>
        <Suspense fallback={<PageFallback />}>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/activate" element={<ActivateAccountPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />

          <Route
            element={
              <ProtectedRoute allowedRoles={['employee', 'manager', 'hr']}>
                <AppShell />
              </ProtectedRoute>
            }
          >
            <Route index element={<RoleHomeRedirect />} />

            {/* Employee routes (strictly employee accounts) */}
            <Route path="/employee" element={<ProtectedRoute allowedRoles={['employee']}><EmployeeDashboard /></ProtectedRoute>} />
            <Route path="/employee/timeline" element={<ProtectedRoute allowedRoles={['employee']}><OnboardingJourneyPage /></ProtectedRoute>} />
            <Route path="/employee/tasks" element={<ProtectedRoute allowedRoles={['employee']}><OnboardingJourneyPage /></ProtectedRoute>} />
            <Route path="/employee/documents" element={<ProtectedRoute allowedRoles={['employee']}><DocumentCentrePage /></ProtectedRoute>} />
            <Route path="/employee/resources" element={<ProtectedRoute allowedRoles={['employee']}><LearningCentrePage /></ProtectedRoute>} />
            <Route path="/employee/people" element={<ProtectedRoute allowedRoles={['employee']}><PeopleConnectionsPage /></ProtectedRoute>} />
            <Route path="/employee/feedback" element={<ProtectedRoute allowedRoles={['employee']}><FeedbackSurveysPage /></ProtectedRoute>} />
            <Route path="/employee/reviews" element={<ProtectedRoute allowedRoles={['employee']}><FeedbackSurveysPage /></ProtectedRoute>} />
            <Route path="/employee/development" element={<ProtectedRoute allowedRoles={['employee']}><DevelopmentPage /></ProtectedRoute>} />
            <Route path="/employee/notifications" element={<ProtectedRoute allowedRoles={['employee']}><EmployeeNotificationsPage /></ProtectedRoute>} />
            <Route path="/employee/support" element={<ProtectedRoute allowedRoles={['employee']}><EmployeeSupportActionsPage /></ProtectedRoute>} />
            <Route path="/employee/copilot" element={<ProtectedRoute allowedRoles={['employee']}><CopilotPage /></ProtectedRoute>} />

            {/* Manager routes (managers + HR leads managing direct reports) */}
            <Route path="/manager" element={<ProtectedRoute allowedRoles={['manager']} allowManagingHr><ManagerDashboard /></ProtectedRoute>} />
            <Route path="/manager/team" element={<ProtectedRoute allowedRoles={['manager']} allowManagingHr><ManagerTeamPage /></ProtectedRoute>} />
            <Route path="/manager/team/:employeeId" element={<ProtectedRoute allowedRoles={['manager']} allowManagingHr><ManagerEmployeeDetailPage /></ProtectedRoute>} />
            <Route path="/manager/goals" element={<ProtectedRoute allowedRoles={['manager']} allowManagingHr><ManagerTeamPage /></ProtectedRoute>} />
            <Route path="/manager/buddies" element={<ProtectedRoute allowedRoles={['manager']} allowManagingHr><ManagerTeamPage /></ProtectedRoute>} />
            <Route path="/manager/shadowing" element={<ProtectedRoute allowedRoles={['manager']} allowManagingHr><ManagerTeamPage /></ProtectedRoute>} />
            <Route path="/manager/nudges" element={<ProtectedRoute allowedRoles={['manager']} allowManagingHr><ManagerNudgesPage /></ProtectedRoute>} />
            <Route path="/manager/approvals" element={<ProtectedRoute allowedRoles={['manager']} allowManagingHr><ManagerApprovalsPage /></ProtectedRoute>} />
            <Route
              path="/manager/copilot"
              element={
                <ProtectedRoute allowedRoles={['manager']} allowManagingHr>
                  <CopilotWorkspace scope="manager" />
                </ProtectedRoute>
              }
            />

            {/* HR routes (strictly HR accounts) */}
            <Route path="/hr" element={<ProtectedRoute allowedRoles={['hr']}><HRDashboard /></ProtectedRoute>} />
            <Route path="/hr/employees" element={<ProtectedRoute allowedRoles={['hr']}><HREmployeesPage /></ProtectedRoute>} />
            <Route path="/hr/management" element={<ProtectedRoute allowedRoles={['hr']}><HREmployeeManagementPage /></ProtectedRoute>} />
            <Route path="/hr/management/new" element={<ProtectedRoute allowedRoles={['hr']}><HRAddEmployeePage /></ProtectedRoute>} />
            <Route path="/hr/management/:employeeId" element={<ProtectedRoute allowedRoles={['hr']}><HREmployeeDetailPage /></ProtectedRoute>} />
            <Route path="/hr/analytics" element={<ProtectedRoute allowedRoles={['hr']}><HRAnalyticsPage /></ProtectedRoute>} />
            <Route path="/hr/departments" element={<ProtectedRoute allowedRoles={['hr']}><HRAnalyticsPage /></ProtectedRoute>} />
            <Route path="/hr/phases" element={<ProtectedRoute allowedRoles={['hr']}><HRAnalyticsPage /></ProtectedRoute>} />
            <Route path="/hr/health" element={<ProtectedRoute allowedRoles={['hr']}><HRHealthPage /></ProtectedRoute>} />
            <Route path="/hr/friction" element={<ProtectedRoute allowedRoles={['hr']}><HRFrictionPage /></ProtectedRoute>} />
            <Route path="/hr/risks" element={<ProtectedRoute allowedRoles={['hr']}><HRFrictionPage /></ProtectedRoute>} />
            <Route path="/hr/interventions" element={<ProtectedRoute allowedRoles={['hr']}><HRInterventionsPage /></ProtectedRoute>} />
            <Route path="/hr/memory" element={<ProtectedRoute allowedRoles={['hr']}><HROnboardingMemoryPage /></ProtectedRoute>} />
            <Route
              path="/hr/copilot"
              element={
                <ProtectedRoute allowedRoles={['hr']}>
                  <CopilotWorkspace scope="hr" />
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
        </Suspense>
      </BrowserRouter>
    </RoleProvider>
  )
}

export default App
