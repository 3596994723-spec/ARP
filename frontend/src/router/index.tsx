import { createBrowserRouter, Navigate } from 'react-router-dom';
import AppLayout from '@/components/layout/AppLayout';
import AuthLayout from '@/components/layout/AuthLayout';
import HomeView from '@/views/HomeView';
import DashboardView from '@/views/DashboardView';
import ReportListView from '@/views/ReportListView';
import ReportDetailView from '@/views/ReportDetailView';
import ConflictView from '@/views/ConflictView';
import ChatView from '@/views/ChatView';
import LoginView from '@/views/LoginView';
import RegisterView from '@/views/RegisterView';
import RiskAnalysisReportView from '@/views/RiskAnalysisReportView';
import RiskAnalysisDetailView from '@/views/RiskAnalysisDetailView';

export const router = createBrowserRouter([
  // 认证相关页面（独立布局）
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

  // 主应用页面
  {
    path: '/',
    element: <AppLayout />,
    children: [
      { index: true, element: <Navigate to="/home" replace /> },
      { path: 'home', element: <HomeView /> },
      { path: 'dashboard', element: <DashboardView /> },
      { path: 'dashboard/:taskId', element: <DashboardView /> },
      { path: 'reports', element: <ReportListView /> },
      { path: 'reports/:reportId', element: <ReportDetailView /> },
      { path: 'conflict', element: <ConflictView /> },
      { path: 'conflict/:taskId', element: <ConflictView /> },
      { path: 'chat', element: <ChatView /> },
      { path: 'chat/:conversationId', element: <ChatView /> },
      { path: 'risk-report', element: <RiskAnalysisReportView /> },
      { path: 'risk-report/:reportId', element: <RiskAnalysisReportView /> },
      { path: 'risk-report/:reportId/detail', element: <RiskAnalysisDetailView /> },
    ],
  },
  { path: '*', element: <Navigate to="/home" replace /> },
]);
