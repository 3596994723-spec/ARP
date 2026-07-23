// 格式化金额
export function formatMoney(value: number, unit: string = '元', decimals: number = 2): string {
  if (value >= 100000000) {
    return `${(value / 100000000).toFixed(decimals)}亿`;
  }
  if (value >= 10000) {
    return `${(value / 10000).toFixed(decimals)}万`;
  }
  return value.toLocaleString('zh-CN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

// 格式化百分比
export function formatPercent(value: number, decimals: number = 2): string {
  return `${value.toFixed(decimals)}%`;
}

// 格式化日期
export function formatDate(date: string | Date, format: string = 'YYYY-MM-DD'): string {
  const d = typeof date === 'string' ? new Date(date) : date;
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  const hours = String(d.getHours()).padStart(2, '0');
  const minutes = String(d.getMinutes()).padStart(2, '0');
  
  return format
    .replace('YYYY', String(year))
    .replace('MM', month)
    .replace('DD', day)
    .replace('HH', hours)
    .replace('mm', minutes);
}

// 格式化文件大小
export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

// 格式化数字
export function formatNumber(value: number, decimals: number = 2): string {
  return value.toLocaleString('zh-CN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

// 格式化日期时间
export function formatDateTime(date: string | Date): string {
  return formatDate(date, 'YYYY-MM-DD HH:mm');
}

// 相对时间格式化
export function formatRelativeTime(dateStr: string | null | undefined): string {
  if (!dateStr) return '';
  const date = new Date(dateStr);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);
  
  if (minutes < 1) return '刚刚';
  if (minutes < 60) return `${minutes}分钟前`;
  if (hours < 24) return `${hours}小时前`;
  if (days < 7) return `${days}天前`;
  return formatDate(dateStr, 'YYYY-MM-DD');
}

// 处理文本转义字符
export function unescapeText(text: string | null | undefined): string {
  if (text == null || text === '') return '';
  let result = String(text)
    .replace(/&quot;/g, '"')
    .replace(/&#34;/g, '"')
    .replace(/&apos;/g, "'")
    .replace(/&#39;/g, "'")
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&ldquo;/g, '\u201c')
    .replace(/&rdquo;/g, '\u201d')
    .replace(/&lsquo;/g, '\u2018')
    .replace(/&rsquo;/g, '\u2019')
    .replace(/&#8220;/g, '\u201c')
    .replace(/&#8221;/g, '\u201d')
    .replace(/&#8216;/g, '\u2018')
    .replace(/&#8217;/g, '\u2019');
  
  let prevResult = '';
  let maxIterations = 10;
  while (prevResult !== result && maxIterations > 0) {
    prevResult = result;
    let output = '';
    let i = 0;
    while (i < result.length) {
      if (result[i] === '\\' && i + 1 < result.length) {
        const nextChar = result[i + 1];
        switch (nextChar) {
          case '"':
            output += '"';
            i += 2;
            break;
          case "'":
            output += "'";
            i += 2;
            break;
          case 'n':
            output += '\n';
            i += 2;
            break;
          case 't':
            output += '\t';
            i += 2;
            break;
          case 'r':
            output += '\r';
            i += 2;
            break;
          case '\\':
            output += '\\';
            i += 2;
            break;
          case '/':
            output += '/';
            i += 2;
            break;
          case '\u201c':
            output += '\u201c';
            i += 2;
            break;
          case '\u201d':
            output += '\u201d';
            i += 2;
            break;
          case '\u2018':
            output += '\u2018';
            i += 2;
            break;
          case '\u2019':
            output += '\u2019';
            i += 2;
            break;
          default:
            output += nextChar;
            i += 2;
        }
      } else {
        output += result[i];
        i += 1;
      }
    }
    result = output;
    maxIterations--;
  }
  return result;
}
