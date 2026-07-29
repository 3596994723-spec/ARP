import { Search, X } from 'lucide-react';
import { useState } from 'react';
import clsx from 'clsx';

interface SearchInputProps {
  value: string;
  onChange: (value: string) => void;
  onSearch?: () => void;
  placeholder?: string;
  className?: string;
  autoFocus?: boolean;
  inputRef?: React.RefObject<HTMLInputElement>;
}

function SearchInput({ value, onChange, onSearch, placeholder = '搜索...', className, autoFocus, inputRef }: SearchInputProps) {
  const [focused, setFocused] = useState(false);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      onSearch?.();
    } else if (e.key === 'Escape') {
      e.preventDefault();
      if (value) {
        onChange('');
      }
    }
  };

  return (
    <div
      className={clsx(
        'relative flex items-center rounded-lg border transition-all',
        focused
          ? 'border-primary-300 ring-2 ring-primary-500/10'
          : 'border-slate-200 hover:border-slate-300',
        className
      )}
    >
      <Search className="w-4 h-4 text-slate-400 ml-3 flex-shrink-0" />
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKeyDown}
        onFocus={() => setFocused(true)}
        onBlur={() => setFocused(false)}
        placeholder={placeholder}
        autoFocus={autoFocus}
        ref={inputRef}
        data-global-search-input
        className="w-full px-2 py-2 text-sm text-slate-700 placeholder:text-slate-400 bg-transparent focus:outline-none"
      />
      {value && (
        <button
          onClick={() => onChange('')}
          className="p-1 mr-1 text-slate-400 hover:text-slate-600 rounded"
          title="清除"
          type="button"
        >
          <X className="w-4 h-4" />
        </button>
      )}
    </div>
  );
}

export default SearchInput;
