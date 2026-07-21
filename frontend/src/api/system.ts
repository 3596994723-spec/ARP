import { get } from './index';

export interface HealthStatus {
  status: string;
  version: string;
  timestamp: string;
}

export interface SystemConfig {
  [key: string]: any;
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
