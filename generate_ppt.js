/**
 * 审报通 - 路演PPT
 * 主题：Midnight Executive（深蓝商务风）
 */
const PptxGenJS = require("pptxgenjs");

const pres = new PptxGenJS();
pres.layout = "LAYOUT_16x9";
pres.author = "审报通";
pres.title = "审报通 - 财务分析报告智能生成系统";

// ============================================================
// SLIDE DIMENSIONS
// ============================================================
const SLIDE_W = 10;
const SLIDE_H = 5.625;
const MARGIN = 0.5;
const CONTENT_X = MARGIN;
const CONTENT_Y = MARGIN;
const CONTENT_W = SLIDE_W - 2 * MARGIN;
const CONTENT_H = SLIDE_H - 2 * MARGIN;
const CENTER_X = SLIDE_W / 2;
const CENTER_Y = SLIDE_H / 2;

// ============================================================
// COLOR PALETTE - Midnight Executive
// ============================================================
const COLORS = {
  primary: "1E2761",      // 深海军蓝
  secondary: "CADCFC",    // 冰蓝
  accent: "F97316",       // 橙色点缀
  white: "FFFFFF",
  offWhite: "F0F4FA",     // 浅蓝灰背景
  darkText: "1E2761",
  bodyText: "374151",
  mutedText: "6B7280",
  lightBg: "F8FAFC",
  cardBg: "FFFFFF",
  border: "E2E8F0",
  success: "10B981",
};

// ============================================================
// CONTAINER SYSTEM WITH TEXT OVERFLOW PROTECTION
// ============================================================
function parseImageDimensions(path) {
  const match = path.match(/_(\d+)x(\d+)\.(png|jpg|jpeg|gif|webp)$/i);
  if (match) return { width: parseInt(match[1]), height: parseInt(match[2]) };
  return null;
}
function calculateScaledImageOpts(opts) {
  const { path, w: targetW, h: targetH, x = 0, y = 0, ...rest } = opts;
  if (!path || !targetW || !targetH) return opts;
  const dims = parseImageDimensions(path);
  if (!dims) return opts;
  const imgAspect = dims.width / dims.height;
  const targetAspect = targetW / targetH;
  let scaledW, scaledH, offsetX = 0, offsetY = 0;
  if (imgAspect > targetAspect) {
    scaledW = targetW;
    scaledH = targetW / imgAspect;
    offsetY = (targetH - scaledH) / 2;
  } else {
    scaledH = targetH;
    scaledW = targetH * imgAspect;
    offsetX = (targetW - scaledW) / 2;
  }
  return { path, x: x + offsetX, y: y + offsetY, w: scaledW, h: scaledH, ...rest };
}
function createVirtualNode(type, data, parentX = 0, parentY = 0) {
  const opts = data.opts || {};
  const node = {
    type, data, absX: parentX + (opts.x || 0), absY: parentY + (opts.y || 0),
    w: opts.w || 0, h: opts.h || 0, children: []
  };
  node.addShape = function(shapeType, opts = {}) {
    const child = createVirtualNode("shape", { shapeType, opts }, node.absX, node.absY);
    node.children.push(child); return child;
  };
  node.addText = function(text, opts = {}) {
    const safeOpts = { fit: "shrink", ...opts };
    const child = createVirtualNode("text", { text, opts: safeOpts }, node.absX, node.absY);
    node.children.push(child); return child;
  };
  node.addImage = function(opts = {}) {
    const scaledOpts = calculateScaledImageOpts(opts);
    const child = createVirtualNode("image", { opts: scaledOpts }, node.absX, node.absY);
    node.children.push(child); return child;
  };
  node.addTable = function(tableData, opts = {}) {
    const child = createVirtualNode("table", { tableData, opts }, node.absX, node.absY);
    node.children.push(child); return child;
  };
  return node;
}
function flattenNode(node, realSlide) {
  const absOpts = { ...node.data.opts, x: node.absX, y: node.absY };
  if (node.type === "shape") realSlide.addShape(node.data.shapeType, absOpts);
  else if (node.type === "text") realSlide.addText(node.data.text, absOpts);
  else if (node.type === "image") realSlide.addImage(absOpts);
  else if (node.type === "table") realSlide.addTable(node.data.tableData, absOpts);
  node.children.forEach(child => flattenNode(child, realSlide));
}
const originalAddSlide = pres.addSlide.bind(pres);
pres.addSlide = function(options) {
  const realSlide = originalAddSlide(options);
  const virtualSlide = {
    children: [], _realSlide: realSlide,
    set background(val) { realSlide.background = val; },
    get background() { return realSlide.background; },
    addShape: function(shapeType, opts = {}) {
      const node = createVirtualNode("shape", { shapeType, opts }, 0, 0);
      this.children.push(node); return node;
    },
    addText: function(text, opts = {}) {
      const safeOpts = { fit: "shrink", ...opts };
      const node = createVirtualNode("text", { text, opts: safeOpts }, 0, 0);
      this.children.push(node); return node;
    },
    addImage: function(opts = {}) {
      const scaledOpts = calculateScaledImageOpts(opts);
      const node = createVirtualNode("image", { opts: scaledOpts }, 0, 0);
      this.children.push(node); return node;
    },
    addTable: function(tableData, opts = {}) {
      const node = createVirtualNode("table", { tableData, opts }, 0, 0);
      this.children.push(node); return node;
    },
    addChart: function(chartType, data, opts = {}) {
      realSlide.addChart(chartType, data, opts);
    },
    render: function() {
      this.children.forEach(child => flattenNode(child, realSlide));
    }
  };
  return virtualSlide;
};

// ============================================================
// HELPER FUNCTIONS
// ============================================================

// 添加页脚
function addFooter(slide, pageNum, totalPages) {
  slide.addShape(pres.shapes.RECTANGLE, {
    x: 0, y: SLIDE_H - 0.04, w: SLIDE_W, h: 0.04,
    fill: { color: COLORS.primary }
  });
  slide.addText("审报通 · 财务分析报告智能生成系统", {
    x: MARGIN, y: SLIDE_H - 0.35, w: 4, h: 0.25,
    fontSize: 9, color: COLORS.mutedText,
  });
  slide.addText(`${pageNum} / ${totalPages}`, {
    x: SLIDE_W - MARGIN - 1, y: SLIDE_H - 0.35, w: 1, h: 0.25,
    fontSize: 9, color: COLORS.mutedText, align: "right",
  });
}

// 添加标题（内容页通用）
function addSectionTitle(slide, title, subtitle = "") {
  slide.addShape(pres.shapes.RECTANGLE, {
    x: CONTENT_X, y: CONTENT_Y, w: 0.08, h: 0.4,
    fill: { color: COLORS.accent }
  });
  slide.addText(title, {
    x: CONTENT_X + 0.2, y: CONTENT_Y, w: CONTENT_W - 0.2, h: 0.45,
    fontSize: 28, bold: true, color: COLORS.darkText,
    charSpacing: 1.5,
  });
  if (subtitle) {
    slide.addText(subtitle, {
      x: CONTENT_X + 0.2, y: CONTENT_Y + 0.48, w: CONTENT_W - 0.2, h: 0.3,
      fontSize: 14, color: COLORS.mutedText,
    });
  }
}

const TOTAL_PAGES = 11;

// ============================================================
// SLIDE 1: 封面
// ============================================================
{
  const slide = pres.addSlide();
  slide.background = { color: COLORS.primary };

  // 装饰元素 - 右上角几何图形
  slide.addShape(pres.shapes.OVAL, {
    x: 7.5, y: -1.5, w: 4, h: 4,
    fill: { color: "2A3580" }
  });
  slide.addShape(pres.shapes.OVAL, {
    x: 8.5, y: 3.5, w: 2.5, h: 2.5,
    fill: { color: "2A3580" }
  });

  // 左侧色条
  slide.addShape(pres.shapes.RECTANGLE, {
    x: MARGIN, y: 1.8, w: 0.1, h: 1.5,
    fill: { color: COLORS.accent }
  });

  // 主标题
  slide.addText("审 报 通", {
    x: MARGIN + 0.3, y: 1.8, w: 7, h: 1,
    fontSize: 54, bold: true, color: COLORS.white,
    charSpacing: 8,
  });

  // 副标题
  slide.addText("财务分析报告智能生成系统", {
    x: MARGIN + 0.3, y: 2.9, w: 7, h: 0.5,
    fontSize: 22, color: COLORS.secondary,
    charSpacing: 3,
  });

  // 分隔线
  slide.addShape(pres.shapes.RECTANGLE, {
    x: MARGIN + 0.3, y: 3.6, w: 2, h: 0.03,
    fill: { color: COLORS.accent }
  });

  // 标签语
  slide.addText("上传报表 · 自动分析 · 3分钟出报告", {
    x: MARGIN + 0.3, y: 3.8, w: 6, h: 0.4,
    fontSize: 14, color: "94A3B8",
  });

  slide.render();
}

// ============================================================
// SLIDE 2: 目录
// ============================================================
{
  const slide = pres.addSlide();
  slide.background = { color: COLORS.lightBg };

  addSectionTitle(slide, "目 录", "CONTENTS");

  const items = [
    { num: "01", title: "行业痛点", desc: "财务分析的效率瓶颈" },
    { num: "02", title: "产品定位", desc: "一键生成专业分析报告" },
    { num: "03", title: "核心功能", desc: "四大核心能力" },
    { num: "04", title: "产品演示", desc: "系统操作全流程" },
    { num: "05", title: "技术亮点", desc: "核心技术架构" },
    { num: "06", title: "应用成效", desc: "效率提升与价值" },
  ];

  const startY = 1.3;
  const itemH = 0.55;
  const colW = (CONTENT_W - 0.3) / 2;

  items.forEach((item, i) => {
    const col = i < 3 ? 0 : 1;
    const row = i % 3;
    const x = CONTENT_X + col * (colW + 0.3);
    const y = startY + row * (itemH + 0.15);

    // 数字
    slide.addText(item.num, {
      x: x, y: y, w: 0.6, h: itemH,
      fontSize: 28, bold: true, color: COLORS.secondary,
    });
    // 标题
    slide.addText(item.title, {
      x: x + 0.65, y: y + 0.05, w: colW - 0.7, h: 0.3,
      fontSize: 16, bold: true, color: COLORS.darkText,
    });
    // 描述
    slide.addText(item.desc, {
      x: x + 0.65, y: y + 0.3, w: colW - 0.7, h: 0.25,
      fontSize: 11, color: COLORS.mutedText,
    });
  });

  addFooter(slide, 2, TOTAL_PAGES);
  slide.render();
}

// ============================================================
// SLIDE 3: 行业痛点
// ============================================================
{
  const slide = pres.addSlide();
  slide.background = { color: COLORS.lightBg };

  addSectionTitle(slide, "行业痛点", "财务分析的效率瓶颈");

  const painPoints = [
    { icon: "⏱", title: "耗时费力", desc: "人工出一份报告需半天，80%时间花在重复性工作上" },
    { icon: "🔍", title: "核对繁琐", desc: "数据来源追溯困难，找原始数据反复翻Excel" },
    { icon: "⚠", title: "容易出错", desc: "人工计算指标、勾稽校验，疏漏在所难免" },
    { icon: "📊", title: "格式不一", desc: "不同人员输出报告结构各异，标准化程度低" },
  ];

  const cardW = (CONTENT_W - 0.4) / 2;
  const cardH = 1.6;
  const startY = 1.3;

  painPoints.forEach((pp, i) => {
    const col = i % 2;
    const row = Math.floor(i / 2);
    const x = CONTENT_X + col * (cardW + 0.4);
    const y = startY + row * (cardH + 0.3);

    // 卡片背景
    const card = slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: x, y: y, w: cardW, h: cardH,
      fill: { color: COLORS.cardBg },
      rectRadius: 0.08,
      shadow: { type: "outer", color: "000000", blur: 4, offset: 1, opacity: 0.06 },
    });

    // 左侧色条
    card.addShape(pres.shapes.RECTANGLE, {
      x: 0, y: 0, w: 0.06, h: cardH,
      fill: { color: COLORS.accent }
    });

    // 图标圆圈
    card.addShape(pres.shapes.OVAL, {
      x: 0.3, y: 0.3, w: 0.6, h: 0.6,
      fill: { color: "FFF7ED" }
    });
    card.addText(pp.icon, {
      x: 0.3, y: 0.35, w: 0.6, h: 0.5,
      fontSize: 20, align: "center",
    });

    // 标题
    card.addText(pp.title, {
      x: 1.1, y: 0.35, w: cardW - 1.3, h: 0.4,
      fontSize: 16, bold: true, color: COLORS.darkText,
    });

    // 描述
    card.addText(pp.desc, {
      x: 0.3, y: 1.0, w: cardW - 0.5, h: 0.5,
      fontSize: 12, color: COLORS.bodyText,
      fit: "shrink",
    });
  });

  addFooter(slide, 3, TOTAL_PAGES);
  slide.render();
}

// ============================================================
// SLIDE 4: 产品定位
// ============================================================
{
  const slide = pres.addSlide();
  slide.background = { color: COLORS.primary };

  // 装饰
  slide.addShape(pres.shapes.OVAL, {
    x: -1, y: -1, w: 3, h: 3,
    fill: { color: "2A3580" }
  });
  slide.addShape(pres.shapes.OVAL, {
    x: 8.5, y: 4, w: 2.5, h: 2.5,
    fill: { color: "2A3580" }
  });

  // 核心一句话
  slide.addText("一句话介绍", {
    x: CENTER_X - 3, y: 0.8, w: 6, h: 0.4,
    fontSize: 14, color: COLORS.accent, align: "center",
    charSpacing: 4,
  });

  slide.addText("上传财务报表", {
    x: CENTER_X - 4, y: 1.4, w: 8, h: 0.8,
    fontSize: 36, bold: true, color: COLORS.white, align: "center",
    charSpacing: 3,
  });

  // 箭头
  slide.addText("↓", {
    x: CENTER_X - 0.5, y: 2.2, w: 1, h: 0.5,
    fontSize: 28, color: COLORS.accent, align: "center",
  });

  slide.addText("自动生成专业分析报告", {
    x: CENTER_X - 4, y: 2.7, w: 8, h: 0.8,
    fontSize: 36, bold: true, color: COLORS.white, align: "center",
    charSpacing: 3,
  });

  // 三个核心价值
  const values = [
    { num: "约3分钟", label: "出一份报告" },
    { num: "10大章节", label: "完整分析结构" },
    { num: "全链路", label: "数据可溯源" },
  ];

  const valStartX = 1.5;
  const valW = 2.3;
  const valY = 4.0;

  values.forEach((v, i) => {
    const x = valStartX + i * (valW + 0.3);
    const card = slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: x, y: valY, w: valW, h: 1,
      fill: { color: "2A3580" },
      rectRadius: 0.06,
    });
    card.addText(v.num, {
      x: 0, y: 0.15, w: valW, h: 0.45,
      fontSize: 22, bold: true, color: COLORS.secondary, align: "center",
    });
    card.addText(v.label, {
      x: 0, y: 0.6, w: valW, h: 0.3,
      fontSize: 11, color: "94A3B8", align: "center",
    });
  });

  slide.render();
}

// ============================================================
// SLIDE 5: 核心功能
// ============================================================
{
  const slide = pres.addSlide();
  slide.background = { color: COLORS.lightBg };

  addSectionTitle(slide, "核心功能", "四大核心能力");

  const features = [
    {
      icon: "📄", title: "智能报表解析",
      desc: "自动识别资产负债表、利润表、现金流量表，匹配140+标准会计科目",
      color: "EFF6FF", accent: "3B82F6"
    },
    {
      icon: "📊", title: "自动指标计算",
      desc: "6大类32项核心财务指标自动计算，涵盖偿债、营运、盈利、成长等维度",
      color: "ECFDF5", accent: "10B981"
    },
    {
      icon: "🔗", title: "数据溯源",
      desc: "核心数据全链路可追溯，点击引用直达原始报表对应单元格",
      color: "FEF3C7", accent: "F59E0B"
    },
    {
      icon: "🤖", title: "智能体对话",
      desc: "支持自然语言问答，基于报表数据智能分析，回答也带溯源引用",
      color: "F3E8FF", accent: "8B5CF6"
    },
  ];

  const cardW = (CONTENT_W - 0.6) / 4;
  const cardH = 3.2;
  const startY = 1.4;

  features.forEach((f, i) => {
    const x = CONTENT_X + i * (cardW + 0.2);

    const card = slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: x, y: startY, w: cardW, h: cardH,
      fill: { color: COLORS.cardBg },
      rectRadius: 0.1,
      shadow: { type: "outer", color: "000000", blur: 6, offset: 2, opacity: 0.05 },
    });

    // 顶部色条
    card.addShape(pres.shapes.RECTANGLE, {
      x: 0, y: 0, w: cardW, h: 0.08,
      fill: { color: f.accent }
    });

    // 图标背景
    card.addShape(pres.shapes.OVAL, {
      x: (cardW - 1) / 2, y: 0.4, w: 1, h: 1,
      fill: { color: f.color }
    });
    card.addText(f.icon, {
      x: (cardW - 1) / 2, y: 0.5, w: 1, h: 0.8,
      fontSize: 32, align: "center",
    });

    // 功能编号
    card.addText(`0${i + 1}`, {
      x: 0.2, y: 0.15, w: 0.8, h: 0.3,
      fontSize: 12, bold: true, color: f.accent,
    });

    // 标题
    card.addText(f.title, {
      x: 0.2, y: 1.6, w: cardW - 0.4, h: 0.4,
      fontSize: 16, bold: true, color: COLORS.darkText, align: "center",
    });

    // 分隔线
    card.addShape(pres.shapes.RECTANGLE, {
      x: (cardW - 0.8) / 2, y: 2.05, w: 0.8, h: 0.02,
      fill: { color: f.accent }
    });

    // 描述
    card.addText(f.desc, {
      x: 0.25, y: 2.2, w: cardW - 0.5, h: 0.85,
      fontSize: 11, color: COLORS.bodyText, align: "center",
      lineSpacingMultiple: 1.4,
    });
  });

  addFooter(slide, 5, TOTAL_PAGES);
  slide.render();
}

// ============================================================
// SLIDE 6: 产品演示 - 操作流程
// ============================================================
{
  const slide = pres.addSlide();
  slide.background = { color: COLORS.lightBg };

  addSectionTitle(slide, "产品演示", "三步生成专业报告");

  // 流程步骤
  const steps = [
    { num: "01", title: "上传报表", desc: "拖拽Excel文件到上传区域" },
    { num: "02", title: "开始生成", desc: "点击开始，系统自动分析" },
    { num: "03", title: "查看报告", desc: "10章完整报告+溯源+校验" },
  ];

  const stepW = 2.5;
  const stepH = 2.8;
  const stepY = 1.5;
  const gap = (CONTENT_W - 3 * stepW) / 2;

  steps.forEach((s, i) => {
    const x = CONTENT_X + i * (stepW + gap);

    // 步骤卡片
    const card = slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: x, y: stepY, w: stepW, h: stepH,
      fill: { color: COLORS.cardBg },
      rectRadius: 0.1,
      shadow: { type: "outer", color: "000000", blur: 6, offset: 2, opacity: 0.05 },
    });

    // 大数字
    card.addText(s.num, {
      x: 0, y: 0.25, w: stepW, h: 0.8,
      fontSize: 48, bold: true, color: COLORS.secondary, align: "center",
    });

    // 标题
    card.addText(s.title, {
      x: 0, y: 1.1, w: stepW, h: 0.45,
      fontSize: 20, bold: true, color: COLORS.darkText, align: "center",
    });

    // 分隔线
    card.addShape(pres.shapes.RECTANGLE, {
      x: (stepW - 0.6) / 2, y: 1.6, w: 0.6, h: 0.03,
      fill: { color: COLORS.accent }
    });

    // 描述
    card.addText(s.desc, {
      x: 0.3, y: 1.8, w: stepW - 0.6, h: 0.6,
      fontSize: 12, color: COLORS.bodyText, align: "center",
      lineSpacingMultiple: 1.4,
    });

    // 截图占位框
    card.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: 0.2, y: 2.35, w: stepW - 0.4, h: 0.35,
      fill: { color: "F1F5F9" },
      rectRadius: 0.04,
      line: { color: COLORS.border, width: 1 }
    });
    card.addText("演示截图", {
      x: 0.2, y: 2.4, w: stepW - 0.4, h: 0.25,
      fontSize: 9, color: COLORS.mutedText, align: "center",
    });

    // 箭头
    if (i < 2) {
      slide.addShape(pres.shapes.RIGHT_ARROW, {
        x: x + stepW + gap / 2 - 0.2, y: stepY + stepH / 2 - 0.15, w: 0.4, h: 0.3,
        fill: { color: COLORS.accent }
      });
    }
  });

  // 底部说明
  slide.addText("（详细演示请观看视频）", {
    x: CONTENT_X, y: SLIDE_H - 0.9, w: CONTENT_W, h: 0.3,
    fontSize: 11, color: COLORS.mutedText, align: "center",
  });

  addFooter(slide, 6, TOTAL_PAGES);
  slide.render();
}

// ============================================================
// SLIDE 7: 特色功能 - 数据溯源
// ============================================================
{
  const slide = pres.addSlide();
  slide.background = { color: COLORS.lightBg };

  addSectionTitle(slide, "特色功能：全链路数据溯源", "每个核心数字，都有据可查");

  // 左侧：示意图
  const leftW = 4.5;
  const diagram = slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: CONTENT_X, y: 1.3, w: leftW, h: 3.5,
    fill: { color: COLORS.cardBg },
    rectRadius: 0.08,
    shadow: { type: "outer", color: "000000", blur: 6, offset: 2, opacity: 0.05 },
  });

  diagram.addText("溯源示意图", {
    x: 0.3, y: 0.2, w: leftW - 0.6, h: 0.35,
    fontSize: 13, bold: true, color: COLORS.darkText,
  });

  // 报告层
  const reportBox = diagram.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 0.3, y: 0.7, w: leftW - 0.6, h: 0.8,
    fill: { color: "EFF6FF" },
    rectRadius: 0.05,
    line: { color: "93C5FD", width: 1 }
  });
  reportBox.addText("分析报告", {
    x: 0.2, y: 0.1, w: 2, h: 0.3,
    fontSize: 12, bold: true, color: "1E40AF",
  });
  reportBox.addText("「流动比率为 1.85 ¹」", {
    x: 0.2, y: 0.4, w: 3.5, h: 0.3,
    fontSize: 11, color: COLORS.bodyText,
  });

  // 箭头
  diagram.addShape(pres.shapes.DOWN_ARROW, {
    x: leftW / 2 - 0.15, y: 1.55, w: 0.3, h: 0.35,
    fill: { color: COLORS.accent }
  });

  // 指标计算层
  const calcBox = diagram.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 0.3, y: 1.95, w: leftW - 0.6, h: 0.6,
    fill: { color: "ECFDF5" },
    rectRadius: 0.05,
    line: { color: "6EE7B7", width: 1 }
  });
  calcBox.addText("指标计算引擎", {
    x: 0.2, y: 0.1, w: 3, h: 0.3,
    fontSize: 11, bold: true, color: "065F46",
  });
  calcBox.addText("流动比率 = 流动资产 / 流动负债", {
    x: 0.2, y: 0.3, w: 3.5, h: 0.25,
    fontSize: 10, color: COLORS.bodyText,
  });

  // 箭头
  diagram.addShape(pres.shapes.DOWN_ARROW, {
    x: leftW / 2 - 0.15, y: 2.6, w: 0.3, h: 0.3,
    fill: { color: COLORS.accent }
  });

  // 原始数据层
  const dataBox = diagram.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 0.3, y: 2.95, w: leftW - 0.6, h: 0.45,
    fill: { color: "FEF3C7" },
    rectRadius: 0.05,
    line: { color: "FCD34D", width: 1 }
  });
  dataBox.addText("原始报表数据", {
    x: 0.2, y: 0.1, w: 3, h: 0.25,
    fontSize: 10, bold: true, color: "92400E",
  });

  // 右侧：亮点列表
  const rightX = CONTENT_X + leftW + 0.4;
  const rightW = CONTENT_W - leftW - 0.4;

  slide.addText("核心价值", {
    x: rightX, y: 1.5, w: rightW, h: 0.4,
    fontSize: 18, bold: true, color: COLORS.darkText,
  });

  const highlights = [
    "报告结论 → 计算公式 → 原始数据，三级溯源",
    "点击引用标记，一键直达报表对应单元格",
    "审计场景必备，省去人工翻找数据的时间",
    "支持正向追溯和反向核验",
  ];

  highlights.forEach((h, i) => {
    const y = 2.1 + i * 0.55;
    // 圆点
    slide.addShape(pres.shapes.OVAL, {
      x: rightX, y: y + 0.08, w: 0.15, h: 0.15,
      fill: { color: COLORS.accent }
    });
    slide.addText(h, {
      x: rightX + 0.3, y: y, w: rightW - 0.3, h: 0.35,
      fontSize: 12, color: COLORS.bodyText,
    });
  });

  addFooter(slide, 7, TOTAL_PAGES);
  slide.render();
}

// ============================================================
// SLIDE 8: 特色功能 - 智能体对话
// ============================================================
{
  const slide = pres.addSlide();
  slide.background = { color: COLORS.lightBg };

  addSectionTitle(slide, "特色功能：智能体对话", "24小时在线的财务分析助手");

  // 左侧：亮点
  const leftW = 4;

  slide.addText("能做什么？", {
    x: CONTENT_X, y: 1.5, w: leftW, h: 0.4,
    fontSize: 18, bold: true, color: COLORS.darkText,
  });

  const chatFeatures = [
    { title: "自由提问", desc: "想问什么直接说，不用等报告生成" },
    { title: "基于数据", desc: "所有回答都基于当前报表数据分析" },
    { title: "RAG知识库", desc: "结合专业知识库，回答更精准" },
    { title: "回答可溯源", desc: "回答中的数字也带引用，有据可查" },
    { title: "多轮对话", desc: "支持追问、补充，越聊越深入" },
  ];

  chatFeatures.forEach((f, i) => {
    const y = 2.0 + i * 0.58;
    const card = slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: CONTENT_X, y: y, w: leftW, h: 0.55,
      fill: { color: COLORS.cardBg },
      rectRadius: 0.05,
    });
    // 图标
    card.addShape(pres.shapes.OVAL, {
      x: 0.15, y: 0.1, w: 0.35, h: 0.35,
      fill: { color: "F3E8FF" }
    });
    card.addText(i === 0 ? "💬" : i === 1 ? "📚" : i === 2 ? "🔗" : "🔄", {
      x: 0.15, y: 0.13, w: 0.35, h: 0.3,
      fontSize: 14, align: "center",
    });
    card.addText(f.title, {
      x: 0.65, y: 0.05, w: leftW - 0.8, h: 0.25,
      fontSize: 12, bold: true, color: COLORS.darkText,
    });
    card.addText(f.desc, {
      x: 0.65, y: 0.28, w: leftW - 0.8, h: 0.22,
      fontSize: 10, color: COLORS.mutedText,
    });
  });

  // 右侧：对话模拟界面
  const chatX = CONTENT_X + leftW + 0.4;
  const chatW = CONTENT_W - leftW - 0.4;
  const chatH = 3.5;
  const chatY = 1.3;

  const chatBox = slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: chatX, y: chatY, w: chatW, h: chatH,
    fill: { color: COLORS.cardBg },
    rectRadius: 0.08,
    shadow: { type: "outer", color: "000000", blur: 6, offset: 2, opacity: 0.05 },
  });

  // 对话标题栏
  chatBox.addShape(pres.shapes.RECTANGLE, {
    x: 0, y: 0, w: chatW, h: 0.5,
    fill: { color: COLORS.primary }
  });
  chatBox.addText("🤖  智能体助手", {
    x: 0.3, y: 0.1, w: chatW - 0.6, h: 0.3,
    fontSize: 12, bold: true, color: COLORS.white,
  });

  // 用户问题
  const qBox = chatBox.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: chatW - 2.8, y: 0.7, w: 2.6, h: 0.5,
    fill: { color: "E0E7FF" },
    rectRadius: 0.06,
  });
  qBox.addText("这家公司的偿债能力怎么样？", {
    x: 0.15, y: 0.1, w: 2.3, h: 0.3,
    fontSize: 10, color: COLORS.darkText,
  });

  // AI回答
  const aBox = chatBox.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 0.2, y: 1.35, w: chatW - 0.6, h: 1.6,
    fill: { color: "F1F5F9" },
    rectRadius: 0.06,
  });
  aBox.addText("根据财务数据分析：", {
    x: 0.15, y: 0.1, w: chatW - 0.9, h: 0.25,
    fontSize: 10, bold: true, color: COLORS.darkText,
  });
  aBox.addText("• 流动比率 1.85¹，处于合理区间", {
    x: 0.15, y: 0.35, w: chatW - 0.9, h: 0.22,
    fontSize: 9, color: COLORS.bodyText,
  });
  aBox.addText("• 资产负债率 45.2%²，财务结构稳健", {
    x: 0.15, y: 0.57, w: chatW - 0.9, h: 0.22,
    fontSize: 9, color: COLORS.bodyText,
  });
  aBox.addText("• 利息保障倍数 8.3³，偿债能力较强", {
    x: 0.15, y: 0.79, w: chatW - 0.9, h: 0.22,
    fontSize: 9, color: COLORS.bodyText,
  });
  aBox.addText("总体来看，公司短期和长期偿债能力均处于较好水平。", {
    x: 0.15, y: 1.1, w: chatW - 0.9, h: 0.35,
    fontSize: 9, color: COLORS.bodyText,
  });
  // 引用上标
  aBox.addText("¹²³ 数据可溯源", {
    x: 0.15, y: 1.4, w: chatW - 0.9, h: 0.15,
    fontSize: 8, color: COLORS.accent,
  });

  // 输入框
  chatBox.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 0.2, y: chatH - 0.5, w: chatW - 0.4, h: 0.35,
    fill: { color: "F8FAFC" },
    rectRadius: 0.05,
    line: { color: COLORS.border, width: 1 }
  });
  chatBox.addText("输入你的问题...", {
    x: 0.3, y: chatH - 0.45, w: chatW - 1, h: 0.25,
    fontSize: 9, color: COLORS.mutedText,
  });
  chatBox.addShape(pres.shapes.OVAL, {
    x: chatW - 0.65, y: chatH - 0.47, w: 0.3, h: 0.3,
    fill: { color: COLORS.accent }
  });
  chatBox.addText("➤", {
    x: chatW - 0.65, y: chatH - 0.44, w: 0.3, h: 0.25,
    fontSize: 10, color: COLORS.white, align: "center",
  });

  addFooter(slide, 8, TOTAL_PAGES);
  slide.render();
}

// ============================================================
// SLIDE 9: 技术架构
// ============================================================
{
  const slide = pres.addSlide();
  slide.background = { color: COLORS.lightBg };

  addSectionTitle(slide, "技术架构", "三层架构 + Agent引擎 + RAG知识库");

  // 三层架构图
  const archW = 5.5;
  const archX = CONTENT_X + (CONTENT_W - archW) / 2;
  const archY = 1.4;
  const layerH = 0.9;
  const layerGap = 0.25;

  const layers = [
    {
      title: "表现层",
      items: ["报告展示", "数据溯源", "智能体对话", "勾稽校验"],
      color: "DBEAFE", textColor: "1E40AF", border: "93C5FD"
    },
    {
      title: "业务层",
      items: ["Agent引擎", "规则引擎", "RAG检索", "MCP工具"],
      color: "CFFAFE", textColor: "155E75", border: "67E8F9"
    },
    {
      title: "数据层",
      items: ["报表解析", "科目映射", "指标计算", "报告生成"],
      color: "D1FAE5", textColor: "065F46", border: "6EE7B7"
    },
  ];

  layers.forEach((layer, i) => {
    const y = archY + i * (layerH + layerGap);
    const box = slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: archX, y: y, w: archW, h: layerH,
      fill: { color: layer.color },
      rectRadius: 0.06,
      line: { color: layer.border, width: 1.5 }
    });

    // 层标题
    box.addShape(pres.shapes.RECTANGLE, {
      x: 0, y: 0, w: 1.2, h: layerH,
      fill: { color: layer.textColor }
    });
    box.addText(layer.title, {
      x: 0, y: 0.3, w: 1.2, h: 0.35,
      fontSize: 14, bold: true, color: COLORS.white, align: "center",
    });

    // 功能点
    const itemW = (archW - 1.2) / layer.items.length;
    layer.items.forEach((item, j) => {
      const ix = 1.2 + j * itemW;
      box.addShape(pres.shapes.ROUNDED_RECTANGLE, {
        x: ix + 0.1, y: 0.2, w: itemW - 0.2, h: 0.5,
        fill: { color: "FFFFFF" },
        rectRadius: 0.04,
      });
      box.addText(item, {
        x: ix + 0.1, y: 0.3, w: itemW - 0.2, h: 0.3,
        fontSize: 11, color: layer.textColor, align: "center",
        bold: true,
      });
    });
  });

  // 技术亮点
  const techY = archY + 3 * (layerH + layerGap) + 0.1;
  const techItems = [
    "自研Agent任务编排引擎",
    "RAG混合检索知识库",
    "MCP协议工具化调用",
    "规则+LLM混合生成架构",
    "140+标准会计科目库",
  ];

  techItems.forEach((item, i) => {
    const itemW = (CONTENT_W - 0.4) / techItems.length;
    const tx = CONTENT_X + i * (itemW + 0.1);
    const card = slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: tx, y: techY, w: itemW, h: 0.45,
      fill: { color: COLORS.cardBg },
      rectRadius: 0.04,
    });
    card.addText("✓ " + item, {
      x: 0.1, y: 0.1, w: itemW - 0.2, h: 0.25,
      fontSize: 10, color: COLORS.bodyText,
    });
  });

  addFooter(slide, 9, TOTAL_PAGES);
  slide.render();
}

// ============================================================
// SLIDE 10: 应用成效
// ============================================================
{
  const slide = pres.addSlide();
  slide.background = { color: COLORS.lightBg };

  addSectionTitle(slide, "应用成效", "效率与质量的双重提升");

  // 三个大数字
  const stats = [
    { num: "~98%", label: "效率提升", sub: "人工半天 → AI约3分钟", accent: COLORS.accent },
    { num: "100%", label: "指标计算", sub: "规则引擎驱动，结果一致", accent: "10B981" },
    { num: "全链路", label: "数据溯源", sub: "核心数据有据可查", accent: "8B5CF6" },
  ];

  const statW = (CONTENT_W - 0.6) / 3;
  const statH = 2;
  const statY = 1.4;

  stats.forEach((s, i) => {
    const x = CONTENT_X + i * (statW + 0.3);
    const card = slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: x, y: statY, w: statW, h: statH,
      fill: { color: COLORS.cardBg },
      rectRadius: 0.1,
      shadow: { type: "outer", color: "000000", blur: 8, offset: 2, opacity: 0.06 },
    });

    // 顶部装饰条
    card.addShape(pres.shapes.RECTANGLE, {
      x: 0, y: 0, w: statW, h: 0.06,
      fill: { color: s.accent }
    });

    // 大数字
    card.addText(s.num, {
      x: 0, y: 0.35, w: statW, h: 0.9,
      fontSize: 52, bold: true, color: s.accent, align: "center",
    });

    // 分隔线
    card.addShape(pres.shapes.RECTANGLE, {
      x: (statW - 0.8) / 2, y: 1.3, w: 0.8, h: 0.02,
      fill: { color: s.accent }
    });

    // 标签
    card.addText(s.label, {
      x: 0, y: 1.4, w: statW, h: 0.35,
      fontSize: 16, bold: true, color: COLORS.darkText, align: "center",
    });

    // 副标签
    card.addText(s.sub, {
      x: 0, y: 1.7, w: statW, h: 0.25,
      fontSize: 11, color: COLORS.mutedText, align: "center",
    });
  });

  // 底部补充说明
  const noteY = statY + statH + 0.3;
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: CONTENT_X, y: noteY, w: CONTENT_W, h: 0.6,
    fill: { color: "FFFBEB" },
    rectRadius: 0.06,
    line: { color: "FDE68A", width: 1 }
  });
  slide.addText("💡  基于实测数据：单份报表人工分析约4小时，AI生成约3分钟，效率提升约98.7%", {
    x: CONTENT_X + 0.3, y: noteY + 0.18, w: CONTENT_W - 0.6, h: 0.25,
    fontSize: 12, color: "92400E",
  });

  addFooter(slide, 10, TOTAL_PAGES);
  slide.render();
}

// ============================================================
// SLIDE 11: 感谢页
// ============================================================
{
  const slide = pres.addSlide();
  slide.background = { color: COLORS.primary };

  // 装饰元素
  slide.addShape(pres.shapes.OVAL, {
    x: -1.5, y: 3, w: 4, h: 4,
    fill: { color: "2A3580" }
  });
  slide.addShape(pres.shapes.OVAL, {
    x: 8, y: -1.5, w: 3.5, h: 3.5,
    fill: { color: "2A3580" }
  });

  // 主标题
  slide.addText("谢 谢 观 看", {
    x: 0, y: 1.8, w: SLIDE_W, h: 1,
    fontSize: 52, bold: true, color: COLORS.white, align: "center",
    charSpacing: 8,
  });

  // 副标题
  slide.addText("审报通 · 让财务分析更高效", {
    x: 0, y: 2.9, w: SLIDE_W, h: 0.5,
    fontSize: 20, color: COLORS.secondary, align: "center",
    charSpacing: 4,
  });

  // 分隔线
  slide.addShape(pres.shapes.RECTANGLE, {
    x: CENTER_X - 1, y: 3.6, w: 2, h: 0.03,
    fill: { color: COLORS.accent }
  });

  slide.addText("Thank You", {
    x: 0, y: 3.8, w: SLIDE_W, h: 0.4,
    fontSize: 14, color: "64748B", align: "center",
    charSpacing: 6,
  });

  slide.render();
}

// ============================================================
// 保存文件
// ============================================================
pres.writeFile({ fileName: "d:\\Codeproject\\AuditReportPass\\审报通_路演PPT.pptx" })
  .then(() => {
    console.log("✅ PPT已生成：审报通_路演PPT.pptx");
  })
  .catch(err => {
    console.error("生成失败：", err);
  });
