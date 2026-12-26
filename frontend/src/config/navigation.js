import {
  LayoutDashboard,
  Route,
  FileText,
  BookOpen,
  Users,
  MessageSquareHeart,
  Sparkles,
  TrendingUp,
  BellRing,
  ShieldCheck,
  Building2,
  BarChart3,
  Activity,
  BrainCircuit,
  UserPlus,
} from 'lucide-react'

export const ROLES = {
  employee: {
    id: 'employee',
    label: 'New Joiner',
    shortLabel: 'Employee',
    defaultPath: '/employee',
    accent: 'blue',
    badgeClass: 'bg-blue-50 text-blue-700 border-blue-200',
    description: 'Personal 90-day onboarding journey & AI Copilot',
    personaNote: 'JWT-authenticated employee workspace with self-only access',
  },
  manager: {
    id: 'manager',
    label: 'Hiring Manager',
    shortLabel: 'Manager',
    defaultPath: '/manager',
    accent: 'violet',
    badgeClass: 'bg-violet-50 text-violet-700 border-violet-200',
    description: 'Team progress, blockers, nudges & intervention approvals',
    personaNote: 'Scoped strictly to assigned direct reports',
  },
  hr: {
    id: 'hr',
    label: 'HR Operations',
    shortLabel: 'HR Admin',
    defaultPath: '/hr',
    accent: 'teal',
    badgeClass: 'bg-teal-50 text-teal-700 border-teal-200',
    description: 'Organisation health, onboarding memory & interventions',
    personaNote: 'Organisation-wide analytics with privacy cohort safeguards',
  },
}

export const ROLE_NAVIGATION = {
  employee: [
    {
      section: 'My Onboarding',
      items: [
        { label: 'Overview', to: '/employee', icon: LayoutDashboard, end: true },
        { label: 'My Journey', to: '/employee/timeline', icon: Route },
        { label: 'Document Centre', to: '/employee/documents', icon: FileText },
        { label: 'Learning Centre', to: '/employee/resources', icon: BookOpen },
      ],
    },
    {
      section: 'Growth & People',
      items: [
        { label: 'People Connections', to: '/employee/people', icon: Users },
        { label: 'Feedback & Surveys', to: '/employee/feedback', icon: MessageSquareHeart },
        { label: 'Development', to: '/employee/development', icon: TrendingUp },
        { label: 'Notifications', to: '/employee/notifications', icon: BellRing, accent: 'amber' },
        { label: 'Support Actions', to: '/employee/support', icon: ShieldCheck, accent: 'teal' },
      ],
    },
    {
      section: 'Intelligence',
      items: [
        { label: 'AI Copilot', to: '/employee/copilot', icon: Sparkles, accent: 'violet' },
      ],
    },
  ],
  manager: [
    {
      section: 'Team Workspace',
      items: [
        { label: 'Overview', to: '/manager', icon: LayoutDashboard, end: true },
        { label: 'Assigned Employees', to: '/manager/team', icon: Users },
        { label: 'Smart Nudges', to: '/manager/nudges', icon: BellRing, accent: 'amber' },
        { label: 'Approval Centre', to: '/manager/approvals', icon: ShieldCheck, accent: 'violet' },
      ],
    },
    {
      section: 'Intelligence',
      items: [
        { label: 'AI Manager Copilot', to: '/manager/copilot', icon: Sparkles, accent: 'violet' },
      ],
    },
  ],
  hr: [
    {
      section: 'Organisation',
      items: [
        { label: 'Overview', to: '/hr', icon: LayoutDashboard, end: true },
        { label: 'All Employees', to: '/hr/employees', icon: Building2 },
        { label: 'People Analytics', to: '/hr/analytics', icon: BarChart3 },
      ],
    },
    {
      section: 'Employee Management',
      items: [
        { label: 'Employee Directory', to: '/hr/management', icon: Users, end: true },
        { label: 'Add Employee', to: '/hr/management/new', icon: UserPlus, accent: 'teal' },
      ],
    },
    {
      section: 'Experience Intelligence',
      items: [
        { label: 'Health & Feedback', to: '/hr/health', icon: Activity, accent: 'teal' },
        { label: 'Friction & Nudges', to: '/hr/friction', icon: BellRing, accent: 'amber' },
        { label: 'Interventions', to: '/hr/interventions', icon: ShieldCheck, accent: 'violet' },
        { label: 'Onboarding Memory', to: '/hr/memory', icon: BrainCircuit, accent: 'violet' },
        { label: 'AI HR Copilot', to: '/hr/copilot', icon: Sparkles, accent: 'violet' },
      ],
    },
  ],
}
