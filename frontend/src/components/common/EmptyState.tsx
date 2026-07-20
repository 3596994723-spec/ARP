import { FileX, Inbox, Search, AlertCircle } from 'lucide-react';
import clsx from 'clsx';

type EmptyStateType = 'default' | 'no-data' | 'no-results' | 'error';

interface EmptyStateProps {
  type?: EmptyStateType;
  title: string;
  description?: string;
  action?: React.ReactNode;
  className?: string;
}

const icons = {
  default: Inbox,
  'no-data': FileX,
  'no-results': Search,
  error: AlertCircle,
};

const iconColors = {
  default: 'text-slate-300',
  'no-data': 'text-slate-300',
  'no-results': 'text-slate-300',
  error: 'text-red-300',
};

function EmptyState({ type = 'default', title, description, action, className }: EmptyStateProps) {
  const Icon = icons[type];
  
  return (
    <div className={clsx('flex flex-col items-center justify-center py-12 px-4 text-center', className)}>
      <div className="w-16 h-16 rounded-full bg-slate-50 flex items-center justify-center mb-4">
        <Icon className={clsx('w-8 h-8', iconColors[type])} />
      </div>
      <h3 className="text-base font-medium text-slate-700 mb-1">{title}</h3>
      {description && (
        <p className="text-sm text-slate-500 max-w-sm mb-4">{description}</p>
      )}
      {action}
    </div>
  );
}

export default EmptyState;
