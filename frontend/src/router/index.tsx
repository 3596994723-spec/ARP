import { createBrowserRouter, Navigate } from 'react-router-dom';
import AppLayout from '@/components/layout/AppLayout';
import AuthLayout from '@/components/layout/AuthLayout';
import ProtectedRoute from '@/components/auth/ProtectedRoute';
import PublicRoute from '@/components/auth/PublicRoute';
import HomeView from '@/views/HomeView';
import WorkbenchView from '@/views/WorkbenchView';
import DashboardView from '@/views/DashboardView';
import ReportListView from '@/views/ReportListView';
import ReportDetailView from '@/views/ReportDetailView';
import ChatView from '@/views/ChatView';
import LoginView from '@/views/LoginView';
import RegisterView from '@/views/RegisterView';
import ForgotPasswordView from '@/views/ForgotPasswordView';
import RiskAnalysisDetailView from '@/views/RiskAnalysisDetailView';
import ProfileView from '@/views/ProfileView';
import KnowledgeView from '@/views/KnowledgeView';
import AboutView from '@/views/AboutView';
import NotFoundView from '@/views/NotFoundView';
import RootRedirect from '@/components/auth/RootRedirect';

export const router = createBrowserRouter([
  {
    path: '/',
    element: <RootRedirect />,
  },

  {
    element: <PublicRoute />,
    children: [
      {
        path: '/login',
        element: <AuthLayout />,
        children: [
          { index: true, element: <LoginView /> },
        ],
      },
      {
        path: '/register',
        element: <AuthLayout />,
        children: [
          { index: true, element: <RegisterView /> },
        ],
      },
      {
        path: '/forgot-password',
        element: <AuthLayout />,
        children: [
          { index: true, element: <ForgotPasswordView /> },
        ],
      },
    ],
  },

  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppLayout />,
        children: [
          { path: 'home', element: <HomeView /> },
          { path: 'workbench', element: <WorkbenchView /> },
          { path: 'dashboard', element: <DashboardView /> },
          { path: 'dashboard/:taskId', element: <DashboardView /> },
          { path: 'reports', element: <ReportListView /> },
          { path: 'reports/:reportId', element: <ReportDetailView /> },
          { path: 'reports/:reportId/risk', element: <RiskAnalysisDetailView /> },
          { path: 'conflict', element: <Navigate to="/dashboard?tab=conflict" replace /> },
          { path: 'conflict/:taskId', element: <Navigate to="/dashboard?tab=conflict" replace /> },
          { path: 'risk', element: <Navigate to="/dashboard?tab=risk" replace /> },
          { path: 'chat', element: <ChatView /> },
          { path: 'chat/:conversationId', element: <ChatView /> },
          { path: 'knowledge', element: <KnowledgeView /> },
          { path: 'report-compare', element: <Navigate to="/reports?type=financial&compare=1" replace /> },
          { path: 'profile', element: <ProfileView /> },
          { path: 'about', element: <AboutView /> },
        ],
      },
    ],
  },

  { path: '*', element: <NotFoundView /> },
]);
