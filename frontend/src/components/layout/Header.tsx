import { Menu, ArrowLeft } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import Breadcrumb from './Breadcrumb';
import { useUIStore } from '@/stores/useUIStore';
import GlobalSearch from '@/components/search/GlobalSearch';

interface HeaderProps {
  title?: string;
  subtitle?: string;
  actions?: React.ReactNode;
  showMenuButton?: boolean;
  onBack?: () => void;
}

function Header({ title, subtitle, actions, showMenuButton = true, onBack }: HeaderProps) {
  const { openMobileSidebar } = useUIStore();
  const navigate = useNavigate();

  return (
    <header className="bg-white/80 backdrop-blur-md border-b border-slate-200 sticky top-0 z-30">
      <div className="px-4 md:px-6 py-3 md:py-4">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            {showMenuButton && (
              <button
                onClick={openMobileSidebar}
                className="p-2 -ml-2 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors md:hidden flex-shrink-0 min-w-11 min-h-11 flex items-center justify-center"
              >
                <Menu className="w-5 h-5" />
              </button>
            )}
            {onBack && (
              <button
                onClick={onBack}
                className="p-2 -ml-2 rounded-lg text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors flex-shrink-0 min-w-11 min-h-11 flex items-center justify-center"
                title="返回"
              >
                <ArrowLeft className="w-5 h-5" />
              </button>
            )}
            <div className="space-y-0.5 min-w-0">
              {title && <h1 className="text-base md:text-xl font-semibold text-slate-900 truncate">{title}</h1>}
              {subtitle ? (
                <p className="text-xs text-slate-500 truncate">{subtitle}</p>
              ) : (
                <div className="hidden sm:block">
                  <Breadcrumb />
                </div>
              )}
            </div>
          </div>
          <div className="flex items-center gap-1 md:gap-3 flex-shrink-0">
            <GlobalSearch />
            {actions}
          </div>
        </div>
      </div>
    </header>
  );
}

export default Header;
