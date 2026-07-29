import clsx from 'clsx';
import type { ReportSection } from '@/types';
import { unescapeText } from '@/utils/format';

interface ReportSectionBlockProps {
  section: ReportSection;
  sectionIndex: number;
  chapterNo: string;
  renderContent: (text: string) => React.ReactNode;
}

function ReportSectionBlock({ section, sectionIndex, chapterNo, renderContent }: ReportSectionBlockProps) {
  const sectionId = `section-${chapterNo}-${sectionIndex}`;

  return (
    <section
      id={sectionId}
      className="scroll-mt-24 first:mt-0"
    >
      {/* Section title */}
      {section.section_title && (
        <div className="flex items-start gap-3 mb-4">
          <div className="w-7 h-7 md:w-8 md:h-8 rounded-lg bg-slate-100 flex items-center justify-center flex-shrink-0 mt-0.5">
            <span className="text-sm font-bold text-slate-700">
              {sectionIndex + 1}
            </span>
          </div>
          <h3 className="text-base md:text-lg font-semibold text-slate-800 leading-snug pt-0.5">
            {unescapeText(section.section_title)}
          </h3>
        </div>
      )}

      {/* Paragraphs */}
      <div className={clsx(
        'text-slate-700 leading-relaxed space-y-4',
        section.section_title ? 'ml-10 md:ml-11' : ''
      )}>
        {section.paragraphs?.map((para, pIdx) => (
          <p key={pIdx} className="text-sm md:text-base leading-7">
            {renderContent(
              typeof para === 'string' ? para : (para.content ?? (para as any).text ?? '')
            )}
          </p>
        ))}
      </div>
    </section>
  );
}

export default ReportSectionBlock;
