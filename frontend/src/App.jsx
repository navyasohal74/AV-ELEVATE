import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { RoleProvider, useAuth } from './context/RoleContext'
import { ROLES } from './config/navigation'
import { ProtectedRoute } from './components/auth/ProtectedRoute'
import { AppShell } from './components/layout/AppShell'
import { LoginPage } from './pages/auth/LoginPage'
import { EmployeeDashboard } from './pages/employee/EmployeeDashboard'
import { OnboardingJourneyPage } from './pages/employee/OnboardingJourneyPage'
import { DocumentCentrePage } from './pages/employee/DocumentCentrePage'
import { LearningCentrePage } from './pages/employee/LearningCentrePage'
import { PeopleConnectionsPage } from './pages/employee/PeopleConnectionsPage'
import { FeedbackSurveysPage } from './pages/employee/FeedbackSurveysPage'
import { DevelopmentPage } from './pages/employee/DevelopmentPage'
import { EmployeeNotificationsPage } from './pages/employee/EmployeeNotificationsPage'
import { CopilotPage } from './pages/employee/CopilotPage'
import { CopilotWorkspace } from './components/copilot/CopilotWorkspace'
import { ManagerDashboard } from './pages/manager/ManagerDashboard'
import { ManagerTeamPage } from './pages/manager/ManagerTeamPage'
import { ManagerEmployeeDetailPage } from './pages/manager/ManagerEmployeeDetailPage'
import { ManagerNudgesPage } from './pages/manager/ManagerNudgesPage'
import { ManagerApprovalsPage } from './pages/manager/ManagerApprovalsPage'
import { HRDashboard } from './pages/hr/HRDashboard'
import { HREmployeesPage } from './pages/hr/HREmployeesPage'
import { HRAnalyticsPage } from './pages/hr/HRAnalyticsPage'
import { HRHealthPage } from './pages/hr/HRHealthPage'
import { HRFrictionPage } from './pages/hr/HRFrictionPage'
import { HRInterventionsPage } from './pages/hr/HRInterventionsPage'
import { ModulePlaceholder } from './pages/shared/ModulePlaceholder'
import { NotFoundPage } from './pages/shared/NotFoundPage'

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
        <Routes>
          <Route path="/login" element={<LoginPage />} />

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
            <Route path="/hr/analytics" element={<ProtectedRoute allowedRoles={['hr']}><HRAnalyticsPage /></ProtectedRoute>} />
            <Route path="/hr/departments" element={<ProtectedRoute allowedRoles={['hr']}><HRAnalyticsPage /></ProtectedRoute>} />
            <Route path="/hr/phases" element={<ProtectedRoute allowedRoles={['hr']}><HRAnalyticsPage /></ProtectedRoute>} />
            <Route path="/hr/health" element={<ProtectedRoute allowedRoles={['hr']}><HRHealthPage /></ProtectedRoute>} />
            <Route path="/hr/friction" element={<ProtectedRoute allowedRoles={['hr']}><HRFrictionPage /></ProtectedRoute>} />
            <Route path="/hr/risks" element={<ProtectedRoute allowedRoles={['hr']}><HRFrictionPage /></ProtectedRoute>} />
            <Route path="/hr/interventions" element={<ProtectedRoute allowedRoles={['hr']}><HRInterventionsPage /></ProtectedRoute>} />
            <Route
              path="/hr/memory"
              element={
                <ProtectedRoute allowedRoles={['hr']}>
                  <ModulePlaceholder
                    title="Onboarding Memory"
                    description="Recurring organisational problems distilled from confidential employee feedback."
                    targetPhase="Phase 7"
                    backTo="/hr"
                  />
                </ProtectedRoute>
              }
            />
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
      </BrowserRouter>
    </RoleProvider>
  )
}

export default App
