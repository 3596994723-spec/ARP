import clsx from 'clsx';

interface MessageCitationProps {
  citationNo: string;
  onClick?: () => void;
  className?: string;
}

function MessageCitation({ citationNo, onClick, className }: MessageCitationProps) {
  return (
    <button
      onClick={onClick}
      className={clsx(
        'inline-flex items-center justify-center text-[11px] font-medium text-primary-600 bg-primary-50 px-1.5 py-0.5 rounded transition-colors hover:bg-primary-100',
        className
      )}
    >
      {citationNo}
    </button>
  );
}

export default MessageCitation;
