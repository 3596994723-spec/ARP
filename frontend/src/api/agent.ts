import { get, post } from './index';

export interface AgentTaskParams {
  task_type: string;
  task_name: string;
  params?: Record<string, any>;
}

export interface AgentTaskResult {
  task_id: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  result?: any;
  progress?: number;
  message?: string;
  error?: string;
}

export interface AgentHealth {
  status: string;
  agents: Record<string, string>;
}

export const agentSubmitTask = (data: AgentTaskParams) => {
  return post<AgentTaskResult>('/agent/tasks', data);
};

export const agentGetTaskResult = (taskId: string) => {
  return get<AgentTaskResult>(`/agent/tasks/${taskId}`);
};

export const agentHealth = () => {
  return get<AgentHealth>('/agent/health');
};
