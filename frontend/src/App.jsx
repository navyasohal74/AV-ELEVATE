import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { RoleProvider } from './context/RoleContext'
import { AppShell } from './components/layout/AppShell'
import { EmployeeDashboard } from './pages/employee/EmployeeDashboard'
import { OnboardingJourneyPage } from './pages/employee/OnboardingJourneyPage'
import { DocumentCentrePage } from './pages/employee/DocumentCentrePage'
import { LearningCentrePage } from './pages/employee/LearningCentrePage'
import { PeopleConnectionsPage } from './pages/employee/PeopleConnectionsPage'
import { FeedbackSurveysPage } from './pages/employee/FeedbackSurveysPage'
import { DevelopmentPage } from './pages/employee/DevelopmentPage'
import { CopilotPage } from './pages/employee/CopilotPage'
import { ManagerDashboard } from './pages/manager/ManagerDashboard'
import { ManagerTeamPage } from './pages/manager/ManagerTeamPage'
import { ManagerEmployeeDetailPage } from './pages/manager/ManagerEmployeeDetailPage'
import { ManagerNudgesPage } from './pages/manager/ManagerNudgesPage'
import { ManagerApprovalsPage } from './pages/manager/ManagerApprovalsPage'
import { HRDashboard } from './pages/hr/HRDashboard'
import { HREmployeesPage } from './pages/hr/HREmployeesPage'
import { HRAnalyticsPage } from './pages/hr/HRAnalyticsPage'
import { HRHealthPage } from './pages/hr/HRHealthPage'
import { HRInterventionsPage } from './pages/hr/HRInterventionsPage'
import { ModulePlaceholder } from './pages/shared/ModulePlaceholder'
import { NotFoundPage } from './pages/shared/NotFoundPage'

export function App() {
  return (
    <RoleProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<Navigate to="/employee" replace />} />

            {/* New Joiner Dashboard & Phase 2 sub-routes */}
            <Route path="/employee" element={<EmployeeDashboard />} />
            <Route path="/employee/timeline" element={<OnboardingJourneyPage />} />
            <Route path="/employee/tasks" element={<OnboardingJourneyPage />} />
            <Route path="/employee/documents" element={<DocumentCentrePage />} />
            <Route path="/employee/resources" element={<LearningCentrePage />} />
            <Route path="/employee/people" element={<PeopleConnectionsPage />} />
            <Route path="/employee/feedback" element={<FeedbackSurveysPage />} />
            <Route path="/employee/reviews" element={<FeedbackSurveysPage />} />
            <Route path="/employee/development" element={<DevelopmentPage />} />
            <Route path="/employee/copilot" element={<CopilotPage />} />

            {/* Hiring Manager Dashboard & Phase 3 routes */}
            <Route path="/manager" element={<ManagerDashboard />} />
            <Route path="/manager/team" element={<ManagerTeamPage />} />
            <Route path="/manager/team/:employeeId" element={<ManagerEmployeeDetailPage />} />
            <Route path="/manager/goals" element={<ManagerTeamPage />} />
            <Route path="/manager/buddies" element={<ManagerTeamPage />} />
            <Route path="/manager/shadowing" element={<ManagerTeamPage />} />
            <Route path="/manager/nudges" element={<ManagerNudgesPage />} />
            <Route path="/manager/approvals" element={<ManagerApprovalsPage />} />
            <Route
              path="/manager/copilot"
              element={
                <ModulePlaceholder
                  title="AI Manager Copilot"
                  description="Manager-scoped Gemini insights and team attention briefs."
                  targetPhase="Phase 5"
                  backTo="/manager"
                />
              }
            />

            {/* HR Dashboard & Phase 3 routes */}
            <Route path="/hr" element={<HRDashboard />} />
            <Route path="/hr/employees" element={<HREmployeesPage />} />
            <Route path="/hr/analytics" element={<HRAnalyticsPage />} />
            <Route path="/hr/departments" element={<HRAnalyticsPage />} />
            <Route path="/hr/phases" element={<HRAnalyticsPage />} />
            <Route path="/hr/health" element={<HRHealthPage />} />
            <Route path="/hr/risks" element={<HRHealthPage />} />
            <Route path="/hr/interventions" element={<HRInterventionsPage />} />
            <Route
              path="/hr/memory"
              element={
                <ModulePlaceholder
                  title="Onboarding Memory"
                  description="Recurring organisational problems distilled from confidential employee feedback."
                  targetPhase="Phase 7"
                  backTo="/hr"
                />
              }
            />
            <Route
              path="/hr/copilot"
              element={
                <ModulePlaceholder
                  title="AI HR Copilot"
                  description="Org-wide RAG + database intelligence assistant for HR leaders."
                  targetPhase="Phase 5"
                  backTo="/hr"
                />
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
