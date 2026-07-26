import { useState, useRef, useEffect } from 'react';
import { PanelLeft, MoreHorizontal, Menu, Sparkles, Bot, ChevronDown, Check } from 'lucide-react';
import { useChatStore } from '@/stores/useChatStore';
import { useSystemStore } from '@/stores/useSystemStore';
import type { ChatEngine } from '@/types';
import clsx from 'clsx';

interface ChatHeaderProps {
  title?: string;
  sidebarCollapsed: boolean;
  onToggleSidebar?: () => void;
  onOpenMobileSidebar?: () => void;
  showAgentBadge?: boolean;
}

const engineOptions: { value: ChatEngine; label: string; icon: typeof Sparkles; color: string; desc: string }[] = [
  { value: 'local', label: 'TRAE智能体', icon: Sparkles, color: 'from-primary-50 to-accent-50 border-primary-100 text-primary-600', desc: '本地运行，数据安全，专业财务分析' },
  { value: 'coze', label: '扣子智能体', icon: Bot, color: 'from-violet-50 to-indigo-50 border-violet-200 text-violet-600', desc: '云端引擎，通用知识，多模态能力' },
];

function ChatHeader({ title, sidebarCollapsed, onToggleSidebar, onOpenMobileSidebar, showAgentBadge = true }: ChatHeaderProps) {
  const { currentEngine, switchEngine } = useChatStore();
  const { config } = useSystemStore();
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const cozeEnabled = config?.coze_enabled ?? false;
  const currentOption = engineOptions.find((o) => o.value === currentEngine) || engineOptions[0];
  const IconComponent = currentOption.icon;

  // 点击外部关闭下拉菜单
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setDropdownOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleEngineChange = (engine: ChatEngine) => {
    switchEngine(engine);
    setDropdownOpen(false);
  };

  return (
    <div className="h-14 px-3 md:px-4 border-b border-slate-100 flex items-center justify-between bg-white flex-shrink-0">
      <div className="flex items-center gap-2 min-w-0 flex-1">
        {/* 移动端菜单按钮 */}
        <button
          onClick={onOpenMobileSidebar}
          className="w-10 h-10 rounded-lg flex items-center justify-center text-slate-500 hover:text-slate-700 hover:bg-slate-100 transition-colors md:hidden flex-shrink-0"
          title="对话列表"
        >
          <Menu className="w-5 h-5" />
        </button>
        <div className="flex items-center gap-2 min-w-0">
          <h1 className="text-sm md:text-base font-medium text-slate-800 truncate">
            {title || '新对话'}
          </h1>
          {/* 智能体引擎切换标签 */}
          {showAgentBadge && (
            <div className="relative flex-shrink-0" ref={dropdownRef}>
              {cozeEnabled ? (
                // 双引擎模式：可切换下拉
                <button
                  onClick={() => setDropdownOpen(!dropdownOpen)}
                  className={clsx(
                    'inline-flex items-center gap-1 px-2 py-0.5 rounded-full border transition-all hover:shadow-sm cursor-pointer',
                    currentEngine === 'local'
                      ? 'bg-gradient-to-r from-primary-50 to-accent-50 border-primary-100'
                      : 'bg-gradient-to-r from-violet-50 to-indigo-50 border-violet-200'
                  )}
                  title="切换智能体引擎"
                >
                  <IconComponent className={clsx(
                    'w-3 h-3',
                    currentEngine === 'local' ? 'text-primary-500' : 'text-violet-500'
                  )} />
                  <span className={clsx(
                    'text-[10px] font-medium',
                    currentEngine === 'local' ? 'text-primary-600' : 'text-violet-600'
                  )}>
                    {currentOption.label}
                  </span>
                  <ChevronDown className={clsx(
                    'w-3 h-3 transition-transform',
                    dropdownOpen ? 'rotate-180' : '',
                    currentEngine === 'local' ? 'text-primary-500' : 'text-violet-500'
                  )} />
                </button>
              ) : (
                // 单引擎模式：仅显示标签，不可切换
                <div
                  className={clsx(
                    'inline-flex items-center gap-1 px-2 py-0.5 rounded-full border',
                    'bg-gradient-to-r from-primary-50 to-accent-50 border-primary-100'
                  )}
                  title="TRAE智能体"
                >
                  <Sparkles className="w-3 h-3 text-primary-500" />
                  <span className="text-[10px] font-medium text-primary-600">
                    TRAE智能体
                  </span>
                </div>
              )}

              {/* 下拉菜单（仅双引擎模式显示） */}
              {cozeEnabled && dropdownOpen && (
                <div className="absolute top-full left-0 mt-1 w-56 bg-white rounded-lg shadow-lg border border-slate-200 py-1 z-50 overflow-hidden">
                  <div className="px-3 py-2 border-b border-slate-100">
                    <div className="text-xs font-medium text-slate-500">选择智能体引擎</div>
                  </div>
                  {engineOptions.map((option) => {
                    const OptionIcon = option.icon;
                    const isActive = currentEngine === option.value;
                    return (
                      <button
                        key={option.value}
                        onClick={() => handleEngineChange(option.value)}
                        className={clsx(
                          'w-full px-3 py-2.5 flex items-start gap-2.5 text-left transition-colors',
                          isActive ? 'bg-slate-50' : 'hover:bg-slate-50'
                        )}
                      >
                        <div className={clsx(
                          'w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0',
                          option.value === 'local' ? 'bg-primary-50' : 'bg-violet-50'
                        )}>
                          <OptionIcon className={clsx(
                            'w-4 h-4',
                            option.value === 'local' ? 'text-primary-500' : 'text-violet-500'
                          )} />
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className={clsx(
                            'text-sm font-medium',
                            isActive ? 'text-slate-800' : 'text-slate-700'
                          )}>
                            {option.label}
                          </div>
                          <div className="text-xs text-slate-500 mt-0.5 line-clamp-2">
                            {option.desc}
                          </div>
                        </div>
                        {isActive && <Check className="w-4 h-4 text-primary-500 flex-shrink-0 mt-1" />}
                      </button>
                    );
                  })}
                  <div className="px-3 py-2 border-t border-slate-100 bg-slate-50/50">
                    <div className="text-[11px] text-slate-400 leading-relaxed">
                      核心财务分析建议使用 TRAE 智能体，确保数据安全
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="flex items-center gap-1 flex-shrink-0">
        <button
          onClick={onToggleSidebar}
          className="w-11 h-11 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors hidden md:flex"
          title={sidebarCollapsed ? '展开对话列表' : '收起对话列表'}
        >
          <PanelLeft className="w-5 h-5" />
        </button>
        <button
          className="w-11 h-11 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors"
          title="更多操作"
        >
          <MoreHorizontal className="w-5 h-5" />
        </button>
      </div>
    </div>
  );
}

export default ChatHeader;
