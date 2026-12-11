import fs from 'node:fs';
import PDFDocument from 'pdfkit';

const CJK_FONT_CANDIDATES = [
  '/Library/Fonts/Arial Unicode.ttf',
  '/System/Library/Fonts/Supplemental/Arial Unicode.ttf',
  '/System/Library/Fonts/Hiragino Sans GB.ttc',
  '/System/Library/Fonts/STHeiti Light.ttc',
  '/System/Library/Fonts/PingFang.ttc',
];

const PAGE = { width: 595.28, height: 841.89, margin: 48 };

export function applyCjkFont(doc) {
  for (const f of CJK_FONT_CANDIDATES) {
    if (!fs.existsSync(f)) continue;
    try {
      doc.font(f);
      return f;
    } catch {
      // TTC 在部分环境需指定 face，换下一个
    }
  }
  console.warn('未找到可用中文字体，PDF 中文可能空白');
  return null;
}

export function questionLabel(seq) {
  return `第 ${seq} 题`;
}

/** 写入单份 PDF（支持纯文本 + 附图）
 * blocks: string | { type:'text', text } | { type:'image', path } | { type:'ascii', text }
 */
export function writePdf(filePath, title, blocks) {
  return new Promise((resolve, reject) => {
    const doc = new PDFDocument({ margin: PAGE.margin, size: 'A4' });
    const stream = fs.createWriteStream(filePath);
    doc.pipe(stream);
    applyCjkFont(doc);
    doc.fontSize(16).text(title, { underline: true });
    doc.moveDown();
    doc.fontSize(11);

    const maxImgW = PAGE.width - PAGE.margin * 2;
    const maxImgH = 220;

    for (const block of blocks) {
      if (block == null || block === '') {
        doc.moveDown(0.5);
        continue;
      }
      if (typeof block === 'string') {
        doc.moveDown(0.35);
        doc.fontSize(11).text(block, { align: 'left', lineGap: 4 });
        continue;
      }
      if (block.type === 'text') {
        doc.moveDown(0.35);
        doc.fontSize(11).text(block.text, { align: 'left', lineGap: 4 });
        continue;
      }
      if (block.type === 'ascii') {
        doc.moveDown(0.3);
        doc.fontSize(9).text(block.text, { align: 'left', lineGap: 2 });
        doc.fontSize(11);
        continue;
      }
      if (block.type === 'image' && block.path && fs.existsSync(block.path)) {
        doc.moveDown(0.3);
        try {
          // 显式计算缩放后高度并推进 doc.y，避免插图与下一题文字叠印
          const img = doc.openImage(block.path);
          const scale = Math.min(maxImgW / img.width, maxImgH / img.height, 1);
          const drawW = img.width * scale;
          const drawH = img.height * scale;
          if (doc.y + drawH + 24 > PAGE.height - PAGE.margin) doc.addPage();
          const x = PAGE.margin + (maxImgW - drawW) / 2;
          const y = doc.y;
          doc.image(img, x, y, { width: drawW, height: drawH });
          doc.y = y + drawH + 10;
        } catch (e) {
          doc.fontSize(10).fillColor('#aa0000').text(`[附图加载失败: ${block.path}]`);
          doc.fillColor('#000000').fontSize(11);
        }
        continue;
      }
    }

    doc.end();
    stream.on('finish', resolve);
    stream.on('error', reject);
  });
}

/** 两列表格行：左列标签、右列内容（自动换行、画边框） */
function measureRowHeight(doc, label, content, labelW, contentW, fontSize = 10) {
  doc.fontSize(fontSize);
  const lh = doc.currentLineHeight(true);
  const labelLines = Math.max(1, Math.ceil(doc.heightOfString(label, { width: labelW - 12 }) / lh));
  const contentLines = Math.max(1, Math.ceil(doc.heightOfString(content, { width: contentW - 12 }) / lh));
  const rows = Math.max(labelLines, contentLines);
  return rows * lh + 12;
}

function drawTableRow(doc, x, y, labelW, contentW, rowH, label, content, { header = false } = {}) {
  const totalW = labelW + contentW;
  doc.lineWidth(header ? 1.2 : 0.5);
  doc.rect(x, y, totalW, rowH).stroke();
  doc.moveTo(x + labelW, y).lineTo(x + labelW, y + rowH).stroke();

  if (header) {
    doc.fontSize(10).fillColor('#333333');
  } else {
    doc.fontSize(10).fillColor('#000000');
  }

  const labelY = y + 6;
  const contentY = y + 6;
  doc.text(label, x + 6, labelY, { width: labelW - 12, align: 'left' });
  doc.text(content, x + labelW + 6, contentY, { width: contentW - 12, align: 'left' });
  doc.fillColor('#000000');
}

/**
 * 答案 + 解题思路合并 PDF（每题一张表：答案 / 核心考点 / 中考高频 / 解题过程）
 */
export function writeAnswerSolutionPdf(filePath, title, sections) {
  return new Promise((resolve, reject) => {
    const doc = new PDFDocument({ margin: PAGE.margin, size: 'A4' });
    const stream = fs.createWriteStream(filePath);
    doc.pipe(stream);
    applyCjkFont(doc);

    const contentW = PAGE.width - PAGE.margin * 2;
    const labelW = 88;
    const valueW = contentW - labelW;
    const x = PAGE.margin;

    doc.fontSize(16).text(title, { underline: true });
    doc.moveDown(0.8);
    doc.fontSize(10).fillColor('#555555').text(
      '说明：每题以表格呈现「答案 → 题型分析 → 解题过程」，便于对照批改。',
    );
    doc.fillColor('#000000');
    doc.moveDown(1);

    let y = doc.y;

    for (let si = 0; si < sections.length; si++) {
      const sec = sections[si];
      doc.fontSize(12).fillColor('#1a1a1a').text(`【${sec.heading}】`, x, y, { width: contentW });
      y = doc.y + 8;

      const rows = [
        { label: '答案', content: sec.answer },
        { label: '核心考点', content: sec.corePoints },
        { label: '中考高频', content: sec.zhongkaoFreq },
        { label: '解题过程', content: sec.solution },
      ];

      // 表头
      const headerH = measureRowHeight(doc, '项目', '内容', labelW, valueW);
      if (y + headerH > PAGE.height - PAGE.margin) {
        doc.addPage();
        y = PAGE.margin;
      }
      drawTableRow(doc, x, y, labelW, valueW, headerH, '项目', '内容', { header: true });
      y += headerH;

      for (const row of rows) {
        const rowH = measureRowHeight(doc, row.label, row.content, labelW, valueW);
        if (y + rowH > PAGE.height - PAGE.margin) {
          doc.addPage();
          y = PAGE.margin;
        }
        drawTableRow(doc, x, y, labelW, valueW, rowH, row.label, row.content);
        y += rowH;
      }

      y += 18;
      doc.y = y;
      // 仅当还有后续题目且当前页剩余空间不足时才翻页，避免末尾空白页
      const isLast = si === sections.length - 1;
      if (!isLast && y > PAGE.height - PAGE.margin - 80) {
        doc.addPage();
        y = PAGE.margin;
        doc.y = y;
      }
    }

    doc.end();
    stream.on('finish', resolve);
    stream.on('error', reject);
  });
}

export function extractBookQuestionNo(idOrItem) {
  if (typeof idOrItem === 'object' && idOrItem?.book_no != null) {
    return idOrItem.book_no;
  }
  const m = String(idOrItem?.id || idOrItem).match(/_q(\d+)$/i);
  return m ? Number(m[1]) : null;
}

/** 按原卷题号排序 items */
export function sortItemsByBookOrder(items) {
  return [...items].sort((a, b) => {
    const na = a.book_no ?? extractBookQuestionNo(a.id) ?? 9999;
    const nb = b.book_no ?? extractBookQuestionNo(b.id) ?? 9999;
    return na - nb;
  });
}

/** @deprecated 兼容旧 wb_*.json 列表 */
export function sortRecordsByBookOrder(records) {
  return sortItemsByBookOrder(records);
}

export function buildTypeAnalysis(item) {
  if (item.type_analysis?.core_points) {
    const cp = item.type_analysis.core_points;
    return {
      core_points: Array.isArray(cp) ? cp.join('、') : cp,
      is_zhongkao_high_freq: Boolean(item.type_analysis.is_zhongkao_high_freq),
      zhongkao_note: item.type_analysis.zhongkao_note || '',
    };
  }

  const core = (item.core_points || []).join('、');
  const blob = `${core} ${item.knowledge_path || ''}`;

  const hasRealExam =
    item.exam_tags?.is_zhongkao_real ||
    (item.variants || []).some((v) => v.exam_tags?.is_zhongkao_real);

  const highPatterns = [
    '绝对值',
    '相反数',
    '有理数',
    '数轴',
    '混合运算',
    '乘方',
    '正负数',
    '实际应用',
    '大小比较',
  ];
  const trendPatterns = ['新定义', '新考法'];
  const midPatterns = ['对折', '单位长度', '积的乘方', '最值'];

  let isHigh = highPatterns.some((k) => blob.includes(k));
  let note = '';

  if (hasRealExam) {
    isHigh = true;
    note = '含江苏/各地中考真题变式';
  } else if (trendPatterns.some((k) => blob.includes(k))) {
    isHigh = true;
    note = '近年江苏中考创新题常见';
  } else if (isHigh) {
    note = '江苏中考选择/填空几乎每年必考';
  } else if (midPatterns.some((k) => blob.includes(k))) {
    isHigh = false;
    note = '月考期中高频；中考多以综合题出现';
  } else {
    isHigh = false;
    note = '单元检测重点，中考间接考查';
  }

  return {
    core_points: core,
    is_zhongkao_high_freq: isHigh,
    zhongkao_note: note,
  };
}

export function formatZhongkaoFreqLine(analysis) {
  const freq = analysis.is_zhongkao_high_freq ? '是' : '否';
  return `${freq}${analysis.zhongkao_note ? `（${analysis.zhongkao_note}）` : ''}`;
}

export function formatTypeAnalysisBlock(analysis) {
  return [
    '【题型分析】',
    `此类题型核心考点：${analysis.core_points}`,
    `历年中考高频考点：${formatZhongkaoFreqLine(analysis)}`,
  ].join('\n');
}
