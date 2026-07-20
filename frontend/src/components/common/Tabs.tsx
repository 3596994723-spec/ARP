import clsx from 'clsx';

interface TabsProps {
  tabs: { key: string; label: string; icon?: React.ReactNode }[];
  activeKey: string;
  onChange: (key: string) => void;
  variant?: 'default' | 'pills' | 'underline';
  size?: 'sm' | 'md';
  className?: string;
}

function Tabs({ tabs, activeKey, onChange, variant = 'default', size = 'md', className }: TabsProps) {
  const variants = {
    default: 'bg-slate-100 p-1 rounded-lg',
    pills: '',
    underline: 'border-b border-slate-200',
  };

  const tabVariants = {
    default: (active: boolean) =>
      clsx(
        'rounded-md transition-all',
        active
          ? 'bg-white text-primary-600 shadow-sm font-medium'
          : 'text-slate-600 hover:text-slate-900'
      ),
    pills: (active: boolean) =>
      clsx(
        'rounded-full transition-all',
        active
          ? 'bg-primary-500 text-white'
          : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
      ),
    underline: (active: boolean) =>
      clsx(
        'border-b-2 -mb-px transition-all',
        active
          ? 'border-primary-500 text-primary-600 font-medium'
          : 'border-transparent text-slate-500 hover:text-slate-700'
      ),
  };

  const sizes = {
    sm: 'px-3 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
  };

  return (
    <div className={clsx(variants[variant], className)}>
      <div className="flex gap-1">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => onChange(tab.key)}
            className={clsx(
              'inline-flex items-center gap-2 font-medium',
              sizes[size],
              tabVariants[variant](activeKey === tab.key)
            )}
          >
            {tab.icon}
            {tab.label}
          </button>
        ))}
      </div>
    </div>
  );
}

export default Tabs;
