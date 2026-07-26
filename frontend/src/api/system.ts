import { get } from './index';

export interface HealthStatus {
  status: string;
  version: string;
  timestamp: string;
}

export interface SystemConfig {
  max_file_size_mb: number;
  allowed_extensions: string[];
  max_files_per_task: number;
  industries: Array<{ code: string; name: string }>;
  statement_types: Array<{ code: string; name: string }>;
  coze_enabled: boolean;
}

export interface Indicator {
  [key: string]: any;
}

export const getHealth = () => {
  return get<HealthStatus>('/system/health');
};

export const getConfig = () => {
  return get<SystemConfig>('/system/config');
};

export const getIndicators = () => {
  return get<Indicator[]>('/system/indicators');
};
