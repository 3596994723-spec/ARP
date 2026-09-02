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

// 检查日期是否有效
function isValidDate(d: Date): boolean {
  return d instanceof Date && !isNaN(d.getTime());
}

// 格式化日期
export function formatDate(date: string | Date | null | undefined, format: string = 'YYYY-MM-DD'): string {
  if (date == null || date === '') return '';
  const d = typeof date === 'string' ? new Date(date) : date;
  if (!isValidDate(d)) return '';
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
  if (!isValidDate(date)) return '';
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

// 修复 LLM 输出的常见 Markdown 格式错误：标题 # 后缺空格、分隔线与标题粘连、以及"无换行"导致的表格/列表全部粘连成一长行
export function normalizeMarkdown(text: string | null | undefined): string {
  if (text == null || text === '') return '';
  let s = String(text);

  // 1) # 后补空格（"###1." → "### 1."、"##📊" → "## 📊"）
  s = s.replace(/(#{1,6})(?=[0-9\u4e00-\u9fff\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}\u{FE0F}])/gu, '$1 ');

  // 2) 标题断行：# 串起点前补换行，保证标题独立成行
  {
    let out = '';
    for (let i = 0; i < s.length; i++) {
      const ch = s[i];
      if (ch === '#') {
        const prev = i > 0 ? s[i - 1] : '';
        if (i !== 0 && prev !== '\n' && prev !== '#') out += '\n';
      }
      out += ch;
    }
    s = out;
  }

  // 3) 表格 reflow：把粘连的表头/分隔/数据行按列重排为规范表格
  s = reflowTables(s);

  // 4) 列表断行：冒号/逗号后紧跟 "-" 或 "数字."（可带空格）→ 补换行
  s = s.replace(/([：:，,、；;])(\s*)(-)(?=[^\s\n])/g, '$1$2\n$3');
  s = s.replace(/([：:，,、；;])(\s*)(\d{1,2})([.、])(?=[^\s\n])/g, '$1$2\n$3$4');

  return s;
}

// 表格重排：定位分隔行(|---|)作为表格锚点，向左收集表头 cells，向右收集数据 cells，按列数重排成规范 GFM 表格
function reflowTables(s: string): string {
  const outParts: string[] = [];
  let rest = s;
  let guard = 0;
  const sepRe = /(?:\|)((?:[ \t]*-{2,}[ \t]*\|)+)/;
  while (guard++ < 40) {
    const m = sepRe.exec(rest);
    if (!m) break;
    const sepStart = m.index;
    const sepRow = m[0];
    const sepEnd = sepStart + sepRow.length;
    const nCols = sepRow.split('|').filter((c) => /^\s*-+$/.test(c.trim())).length || 1;

    const { headCells, prefix, headStart } = scanHeader(rest, sepStart);

    // 数据：分隔行结束 到 下一个标题 #
    let dataEnd = sepEnd;
    while (dataEnd < rest.length && rest[dataEnd] !== '#') dataEnd++;
    const dataRaw = rest.slice(sepEnd, dataEnd);
    const cells = dataRaw.split('|').map((c) => c.trim()).filter((c) => c.length > 0);

    let tb = '';
    if (prefix.trim()) tb += prefix.trim() + '\n';
    tb += '| ' + headCells.join(' | ') + ' |\n';
    tb += '| ' + '--- | '.repeat(Math.max(nCols - 1, 0)) + '--- |\n';
    for (let r = 0; r * nCols < cells.length; r++) {
      const row = cells.slice(r * nCols, r * nCols + nCols);
      if (row.length === 0) continue;
      tb += '| ' + row.join(' | ') + ' |\n';
    }
    outParts.push(rest.slice(0, headStart) + tb);
    rest = rest.slice(dataEnd);
  }
  return outParts.length > 0 ? outParts.join('\n') : s;
}

// 从分隔行向左收集表头 cells；headStart 指向表格块的文本起点（标题或行首）
function scanHeader(rest: string, sepStart: number): {
  headCells: string[];
  prefix: string;
  headStart: number;
} {
  let right = sepStart - 1;
  if (right < 0 || rest[right] !== '|') {
    return { headCells: [], prefix: '', headStart: sepStart };
  }
  const cells: string[] = [];
  while (true) {
    let j = right - 1;
    while (j >= 0 && rest[j] !== '|' && rest[j] !== '\n') j--;
    if (j < 0 || rest[j] !== '|') break;
    cells.unshift(rest.slice(j + 1, right));
    right = j;
  }
  let p = right - 1;
  while (p >= 0 && rest[p] !== '\n') p--;
  const prefix = rest.slice(p + 1, right);
  const headStart = p + 1;
  return { headCells: cells.map((c) => c.trim()).filter(Boolean), prefix, headStart };
}
