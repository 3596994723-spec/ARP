import { TrendingUp, Shield, Activity, Rocket } from 'lucide-react';
import type { ReportChapter, ReportChapterTheme } from '@/types';
import { unescapeText } from '@/utils/format';
import clsx from 'clsx';

interface ChapterThemeConfig {
  gradient: string;
  border: string;
  text: string;
  iconBg: string;
  icon: typeof TrendingUp;
}

const chapterThemeConfig: Record<ReportChapterTheme, ChapterThemeConfig> = {
  profitability: {
    gradient: 'from-blue-50 to-indigo-50',
    border: 'border-blue-100',
    text: 'text-blue-600',
    iconBg: 'bg-blue-100',
    icon: TrendingUp,
  },
  solvency: {
    gradient: 'from-violet-50 to-purple-50',
    border: 'border-violet-100',
    text: 'text-violet-600',
    iconBg: 'bg-violet-100',
    icon: Shield,
  },
  operation: {
    gradient: 'from-emerald-50 to-teal-50',
    border: 'border-emerald-100',
    text: 'text-emerald-600',
    iconBg: 'bg-emerald-100',
    icon: Activity,
  },
  growth: {
    gradient: 'from-amber-50 to-orange-50',
    border: 'border-amber-100',
    text: 'text-amber-600',
    iconBg: 'bg-amber-100',
    icon: Rocket,
  },
};

interface ReportChapterCardProps {
  chapter: ReportChapter;
  children: React.ReactNode;
}

function ReportChapterCard({ chapter, children }: ReportChapterCardProps) {
  const theme = chapter.theme || 'profitability';
  const config = chapterThemeConfig[theme];
  const Icon = config.icon;

  return (
    <article
      id={`chapter-${chapter.chapter_no}`}
      className={clsx(
        'bg-white rounded-card border border-slate-200 shadow-card overflow-hidden scroll-mt-24'
      )}
    >
      {/* Gradient header */}
      <div className={clsx(
        'bg-gradient-to-r px-4 md:px-6 py-3 md:py-4 border-b',
        config.gradient,
        config.border
      )}>
        <div className="flex items-center gap-3 md:gap-4">
          <div className="w-9 h-9 md:w-10 md:h-10 rounded-lg bg-white/80 shadow-sm flex items-center justify-center flex-shrink-0">
            <Icon className={clsx('w-5 h-5 md:w-[22px] md:h-[22px]', config.text)} />
          </div>
          <div className="min-w-0 flex-1">
            <div className={clsx('text-xs font-medium mb-0.5', config.text)}>
              第 {chapter.chapter_no} 章
            </div>
            <h2 className="text-base md:text-lg font-semibold text-slate-900 truncate">
              {unescapeText(chapter.chapter_title)}
            </h2>
          </div>
        </div>
      </div>

      {/* Content area */}
      <div className="p-4 md:p-6">
        {children}
      </div>
    </article>
  );
}

export default ReportChapterCard;
