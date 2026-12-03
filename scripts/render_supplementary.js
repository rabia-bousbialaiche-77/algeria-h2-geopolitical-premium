// Render build/supplementary_content.json (written by scripts/make_supplementary.py) into
// docs/Supplementary_Material.docx: US Letter, Times New Roman, landscape pages for wide tables.
// Usage (from the repository root, Node.js >= 18 with `npm install docx`):
//   node scripts/render_supplementary.js build/supplementary_content.json docs/Supplementary_Material.docx
const fs = require('fs');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  BorderStyle, PageOrientation, ImageRun, Footer, PageNumber, ShadingType, VerticalAlign, TableLayoutType,
} = require('docx');

const blocks = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const FONT = 'Times New Roman';
const PW = 12240, PH = 15840, M = 1440;
const W_PORT = PW - 2 * M, W_LAND = PH - 2 * M;

const run = (t, o = {}) => new TextRun({ text: t, font: FONT, ...o });
// Turn plain text into runs, setting H2 / NH3 / CO2 subscripts.
function rich(text, o = {}) {
  const out = []; const re = /(H2|NH3|CO2|m3)(?![A-Za-z0-9])/g; let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > 0 && /[A-Za-z0-9_]/.test(text[m.index - 1])) continue;
    out.push(run(text.slice(last, m.index), o));
    const [base, sub] = m[1] === 'm3' ? ['m', '3'] : [m[1].replace(/\d+$/, ''), m[1].match(/\d+$/)[0]];
    out.push(run(base, o)); out.push(run(sub, { ...o, [m[1] === 'm3' ? 'superScript' : 'subScript']: true }));
    last = m.index + m[1].length;
  }
  out.push(run(text.slice(last), o));
  return out.filter(r => true);
}
const para = (text, o = {}, po = {}) => new Paragraph({ children: rich(text, o), spacing: { after: 120, line: 276 }, alignment: AlignmentType.JUSTIFIED, ...po });

const thin = { style: BorderStyle.SINGLE, size: 4, color: '000000' };
const thick = { style: BorderStyle.SINGLE, size: 10, color: '000000' };
const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };

function makeTable(b, totalW) {
  const n = b.header.length;
  const wts = b.widths || Array(n).fill(1);
  const sum = wts.reduce((a, x) => a + x, 0);
  let cw = wts.map(x => Math.floor(totalW * x / sum)); cw[n - 1] += totalW - cw.reduce((a, x) => a + x, 0);
  const sz = Math.round((b.font || 9) * 2);
  const cell = (text, i, { bold = false, top = none, bottom = none, span = 1, w = null, align = null, shade = false } = {}) => new TableCell({
    children: [new Paragraph({ children: rich(String(text), { size: sz, bold }), alignment: align || (i === 0 || isNaN(parseFloat(String(text).replace('−', '-'))) && String(text) !== '–' ? AlignmentType.LEFT : AlignmentType.CENTER), spacing: { before: 20, after: 20 } })],
    width: { size: w || cw[i], type: WidthType.DXA }, columnSpan: span,
    borders: { top, bottom, left: none, right: none }, verticalAlign: VerticalAlign.CENTER,
    margins: { left: 50, right: 50 },
    shading: shade ? { type: ShadingType.CLEAR, fill: 'F2F2F2', color: 'auto' } : undefined,
  });
  const rows = [];
  let topDone = false;
  if (b.groups) {
    // group header rows: entries with span 0 are full-width panel labels
    const panel = b.groups.filter(g => g[1] === 0);
    for (const g of panel) {
      rows.push(new TableRow({ children: [new TableCell({ children: [new Paragraph({ children: rich(g[0], { size: sz, bold: true }), spacing: { before: 40, after: 40 } })], width: { size: totalW, type: WidthType.DXA }, columnSpan: n, borders: { top: thick, bottom: none, left: none, right: none } })] }));
      topDone = true;
    }
    const spans = b.groups.filter(g => g[1] > 0);
    if (spans.length) {
      let i = 0; const cells = [];
      for (const [lab, sp] of spans) {
        const w = cw.slice(i, i + sp).reduce((a, x) => a + x, 0);
        cells.push(new TableCell({ children: [new Paragraph({ children: rich(lab, { size: sz, bold: true }), alignment: AlignmentType.CENTER, spacing: { before: 20, after: 20 } })], width: { size: w, type: WidthType.DXA }, columnSpan: sp, borders: { top: topDone ? none : thick, bottom: lab ? thin : none, left: none, right: none }, margins: { left: 50, right: 50 } }));
        i += sp;
      }
      rows.push(new TableRow({ children: cells, tableHeader: true }));
      topDone = true;
    }
  }
  rows.push(new TableRow({ tableHeader: true, children: b.header.map((h, i) => cell(h, i, { bold: true, top: topDone ? none : thick, bottom: thin, align: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER })) }));
  b.rows.forEach((r, ri) => {
    const last = ri === b.rows.length - 1;
    // light separator when the first column changes (grouped rows)
    const newGroup = ri > 0 && r[0] !== b.rows[ri - 1][0] && b.rows.some((x, k) => k > 0 && x[0] === b.rows[k - 1][0]);
    rows.push(new TableRow({ cantSplit: true, children: r.map((v, i) => cell(v, i, { bottom: last ? thick : none, top: newGroup ? { style: BorderStyle.SINGLE, size: 2, color: 'A6A6A6' } : none })) }));
  });
  return new Table({ rows, width: { size: totalW, type: WidthType.DXA }, columnWidths: cw, layout: TableLayoutType.FIXED });
}

const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [run('S', { size: 20 }), new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })] })] });
const sections = []; let cur = null;
function section(land) {
  if (cur && cur.land === land) return cur;
  cur = { land, children: [] }; sections.push(cur); return cur;
}

// headings (and the paragraphs after them) go with a landscape table that follows
blocks.forEach((b, i) => {
  if (b.type !== 'h1') return;
  let j = i + 1; while (j < blocks.length && blocks[j].type === 'p') j++;
  if (blocks[j] && blocks[j].type === 'table' && blocks[j].landscape) for (let k = i; k < j; k++) blocks[k].landscape = true;
});
for (const b of blocks) {
  if (b.type === 'table') {
    const s = section(!!b.landscape);
    const W = b.landscape ? W_LAND : W_PORT;
    if (b.caption) s.children.push(new Paragraph({ children: rich(b.caption, { size: 22, bold: false }).map((r, i) => r), spacing: { before: 240, after: 100 }, keepNext: true, keepLines: true }));
    s.children.push(makeTable(b, W));
    if (b.note) s.children.push(new Paragraph({ children: [run('Note. ', { size: 18, italics: true }), ...rich(b.note, { size: 18 })], spacing: { before: 80, after: 200 }, alignment: AlignmentType.JUSTIFIED }));
    else s.children.push(new Paragraph({ children: [], spacing: { after: 120 } }));
    continue;
  }
  const s = section(!!b.landscape);
  const c = s.children;
  switch (b.type) {
    case 'title': c.push(new Paragraph({ children: [run(b.text, { size: 32, bold: true })], alignment: AlignmentType.CENTER, spacing: { after: 200 } })); break;
    case 'subtitle': c.push(new Paragraph({ children: rich(b.text, { size: 26, bold: true }), alignment: AlignmentType.CENTER, spacing: { after: 200 } })); break;
    case 'authors': c.push(new Paragraph({ children: [run(b.text, { size: 24 })], alignment: AlignmentType.CENTER, spacing: { after: 360 } })); break;
    case 'h1': c.push(new Paragraph({ children: [run(b.text, { size: 26, bold: true })], spacing: { before: 320, after: 140 }, keepNext: true })); break;
    case 'p': c.push(para(b.text, { size: 24 })); break;
    case 'code': b.lines.forEach((l, i) => c.push(new Paragraph({ children: [run(l, { font: 'Courier New', size: 20 })], indent: { left: 567 }, spacing: { after: i === b.lines.length - 1 ? 160 : 0 } }))); break;
    case 'contents': {
      c.push(new Paragraph({ children: [run('Contents', { size: 24, bold: true })], spacing: { before: 200, after: 100 }, keepNext: true }));
      c.push(makeTable({ header: ['Section', 'Content', 'Related part of the article'], rows: b.items, widths: [10, 62, 28], font: 10.5 }, W_PORT));
      c.push(new Paragraph({ children: [], spacing: { after: 120 } }));
      break;
    }
    case 'image': {
      const img = fs.readFileSync(require('path').resolve(__dirname, '..', b.path));
      const w = img.readUInt32BE(16), h = img.readUInt32BE(20);
      const wpx = Math.round(b.width_cm / 2.54 * 96), hpx = Math.round(wpx * h / w);
      c.push(new Paragraph({ children: [new ImageRun({ type: 'png', data: img, transformation: { width: wpx, height: hpx } })], alignment: AlignmentType.CENTER, spacing: { before: 200, after: 80 }, keepNext: true }));
      c.push(new Paragraph({ children: rich(b.caption, { size: 22 }), alignment: AlignmentType.CENTER, spacing: { after: 240 } }));
      break;
    }
    case 'refs':
      c.push(new Paragraph({ children: [run('References', { size: 26, bold: true })], spacing: { before: 320, after: 140 }, keepNext: true }));
      b.items.forEach(r => c.push(new Paragraph({ children: rich(r, { size: 22 }), indent: { left: 360, hanging: 360 }, spacing: { after: 80 } })));
      break;
  }
}

const doc = new Document({
  creator: 'Authors', title: 'Supplementary Material',
  styles: { default: { document: { run: { font: FONT, size: 24 } } } },
  sections: sections.map(s => ({
    properties: { page: { size: { width: PW, height: PH, orientation: s.land ? PageOrientation.LANDSCAPE : PageOrientation.PORTRAIT }, margin: { top: M, bottom: M, left: M, right: M } } },
    footers: { default: footer }, children: s.children,
  })),
});
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(process.argv[3], buf); console.log('written', process.argv[3]); });
