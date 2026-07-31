import { createBrowserRouter } from 'react-router-dom';
import AppLayout from '@/components/layout/AppLayout';
import AuthLayout from '@/components/layout/AuthLayout';
import ProtectedRoute from '@/components/auth/ProtectedRoute';
import PublicRoute from '@/components/auth/PublicRoute';
import HomeView from '@/views/HomeView';
import WorkbenchView from '@/views/WorkbenchView';
import DashboardView from '@/views/DashboardView';
import ReportListView from '@/views/ReportListView';
import ReportDetailView from '@/views/ReportDetailView';
import ConflictView from '@/views/ConflictView';
import ChatView from '@/views/ChatView';
import LoginView from '@/views/LoginView';
import RegisterView from '@/views/RegisterView';
import ForgotPasswordView from '@/views/ForgotPasswordView';
import RiskAnalysisDetailView from '@/views/RiskAnalysisDetailView';
import ProfileView from '@/views/ProfileView';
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
          { path: 'conflict', element: <ConflictView /> },
          { path: 'conflict/:taskId', element: <ConflictView /> },
          { path: 'chat', element: <ChatView /> },
          { path: 'chat/:conversationId', element: <ChatView /> },
          { path: 'profile', element: <ProfileView /> },
        ],
      },
    ],
  },

  { path: '*', element: <RootRedirect /> },
]);
