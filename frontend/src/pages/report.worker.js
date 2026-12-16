import pdfMake from 'pdfmake/build/pdfmake';
import fonts from 'pdfmake/build/vfs_fonts';
import { formatCheckTime, formatNumber, formatPercent, inputType } from '../utils/format';
import { academicNote, indexDocument, ratio, score, sentenceRatio, sourceName } from './readerModel';

const ink = '#182d46';
const blue = '#215685';
const grey = '#475c70';
const rule = () => ({ canvas: [{ type: 'line', x1: 0, x2: 499, y1: 0, y2: 0, lineWidth: 0.6, lineColor: '#c9d6e1' }] });
const heading = text => ({ text, fontSize: 14, color: blue, bold: true, margin: [0, 14, 0, 6] });
const note = text => ({ text, color: grey, fontSize: 9.5, margin: [0, 3, 0, 3] });

// Spans refer to Python code points in the normalized document, never to UTF-16 offsets.
function markedText(text, rows) {
  const chars = Array.from(text);
  const parts = [];
  let cursor = 0;
  for (const row of rows) {
    if (!row.dang_chu_y) continue;
    const ranges = row.marked_ranges?.length ? row.marked_ranges : [[row.vi_tri_bat_dau, row.vi_tri_ket_thuc]];
    for (const [a, b] of ranges) {
      if (!Number.isInteger(a) || !Number.isInteger(b) || a < cursor || b <= a || b > chars.length) continue;
      parts.push(chars.slice(cursor, a).join(''), {
        text: chars.slice(a, b).join(''), background: '#ffedb9', decoration: 'underline', decorationColor: '#a66d0f',
      });
      cursor = b;
    }
  }
  parts.push(chars.slice(cursor).join(''));
  return parts;
}

function sentence({ row, best }) {
  const title = 'Câu ' + (row.thu_tu_doan + 1) + (row.dang_chu_y ? '  ·  Đánh dấu' : '  ·  Không đánh dấu');
  const text = row.noi_dung_chuan_hoa || row.noi_dung_goc;
  const block = [
    { ...rule(), margin: [0, 8, 0, 5] },
    { columns: [{ text: title, bold: true }, { text: 'Hybrid  ' + formatPercent(row.similarity_percentage),
      alignment: 'right', bold: true, color: blue, width: 120 }] },
    { text, margin: [0, 3, 0, 0] },
    note(best ? sourceName(best) + '  ·  Phiên bản #' + best.ma_phien_ban_tai_lieu + '  ·  Đoạn #' + best.ma_doan : 'Chưa lưu đoạn khớp.'),
    note('TF-IDF  ' + score(row.diem_tu_vung_tot_nhat) + '     Cosine gốc  ' + score(row.diem_ngu_nghia_cosine_tot_nhat)
      + '     Ngữ nghĩa  ' + score(row.diem_ngu_nghia_sau_cat_tot_nhat) + '     Hybrid  ' + score(row.diem_tong_hop_tot_nhat)),
  ];
  // Keep normal entries together. An oversized sentence must still be free to span pages.
  return text.length < 450 && !text.includes('\n') && (!best || sourceName(best).length < 120)
    ? [{ stack: block, unbreakable: true }] : block;
}

function source(ref) {
  const evidence = ref.evidence;
  return [
    { text: '#' + ref.thu_hang + '   ' + sourceName(ref), bold: true, margin: [0, 7, 0, 0] },
    note('Phiên bản #' + ref.ma_phien_ban_tai_lieu + '  ·  Hybrid cao nhất ' + formatPercent(ref.similarity_percentage)
      + '  ·  ' + ref.so_doan_dang_chu_y + ' câu đánh dấu'),
    ...(evidence ? [note('Vị trí [' + evidence.start + ', ' + evidence.end + ')  ·  Đoạn ' + evidence.parent_ids.join(', '))] : []),
    ...(ref.reference_text ? [{ text: ref.reference_text, margin: [12, 2, 0, 4], fontSize: 10 }] : []),
    ...(evidence?.attribution ? [note(evidence.attribution)] : []),
  ];
}

function documentDefinition(data) {
  const { summary: s, config: c, input_segments: rows } = data;
  const { sentences } = indexDocument(data);
  const id = '#' + s.ma_lan_kiem_tra;
  const title = 'Báo cáo kiểm tra tương đồng văn bản';
  const original = s.van_ban_goc_dau_vao || data.preprocessing?.original_text;
  const normalized = s.van_ban_chuan_hoa_dau_vao;
  const m2 = c.phuong_phap_tong_hop_diem === 'M2';
  return {
    info: { title: title + ' ' + id, author: 'Similarity' },
    pageSize: 'A4', pageMargins: [48, 60, 48, 54],
    defaultStyle: { font: 'Roboto', fontSize: 10.5, color: ink, lineHeight: 1.22, fontFeatures: ['-liga'] },
    header: { margin: [48, 25, 48, 0], stack: [
      { columns: [{ text: 'SIMILARITY', bold: true, color: blue },
        { text: 'Lượt kiểm tra ' + id, alignment: 'right', color: grey }], margin: [0, 0, 0, 5] }, rule(),
    ] },
    footer: (n, total) => ({ margin: [48, 10, 48, 0], stack: [rule(), {
      columns: [note(formatCheckTime(s)), { ...note('Trang ' + n + ' / ' + total), alignment: 'right' }],
    }] }),
    content: [
      { text: title, bold: true, fontSize: 21, margin: [0, 2, 0, 7] },
      { text: s.ten_tap_tin_dau_vao || inputType(s), bold: true, fontSize: 12 },
      note(inputType(s) + '  ·  ' + formatCheckTime(s) + '  ·  ' + id),
      { margin: [0, 10, 0, 6], table: { widths: ['*', '*'], body: [[
        [note(m2 ? 'Độ phủ vùng tương đồng (M2)' : 'Tỷ lệ theo độ dài'), { text: formatPercent(s.diem_tong_the), fontSize: 21, color: blue, bold: true },
          note(formatNumber(s.tong_do_dai_danh_dau) + ' / ' + formatNumber(s.tong_do_dai_dau_vao) + (m2 ? ' ký tự' : ' đơn vị'))],
        [note('Câu được đánh dấu'), { text: s.so_cau_dang_chu_y + ' / ' + s.so_cau_dau_vao, fontSize: 21, bold: true },
          note('Tỷ lệ câu đánh dấu ' + sentenceRatio(s))],
      ]] }, layout: { fillColor: () => '#edf4fa', hLineWidth: () => 0, vLineWidth: () => 0,
        paddingLeft: () => 10, paddingTop: () => 6, paddingBottom: () => 6 } },
      note('TF-IDF  ·  ' + c.ten_mo_hinh_ngu_nghia + '  ·  Ngưỡng ' + ratio(c.nguong_danh_dau)
        + '  ·  α ' + score(c.alpha) + '  ·  Top-K ' + c.top_k),
      note('Hybrid cao nhất ' + formatPercent(s.diem_ket_hop_cao_nhat)
        + '  ·  Hybrid trung bình theo độ dài ' + formatPercent(s.diem_trung_binh_ket_hop)),
      note(academicNote),
      heading('01   Văn bản đối chiếu'),
      ...(original && original !== normalized ? [{ text: 'Bản gốc', bold: true }, { text: original }] : []),
      ...(normalized ? [note('Bản chuẩn hóa. Phần gạch chân trên nền vàng là vùng được đánh dấu.'),
        { text: markedText(normalized, rows), lineHeight: 1.4 }] : original ? [] : [note('Chưa lưu văn bản.')]),
      heading('02   Nguồn đối chiếu'),
      ...(data.top_references.length ? data.top_references.flatMap(source) : [note('Chưa có nguồn xếp hạng.')]),
      heading('03   Bằng chứng theo câu'),
      ...sentences.flatMap(sentence),
      heading('04   Hướng dẫn diễn giải'),
      ...(m2 ? [{ text: 'M2 là tỷ lệ ký tự NFC ngoài khoảng trắng thuộc hợp các vùng đạt ngưỡng. Một ký tự chỉ được tính một lần. Với câu dài, chỉ phần được đánh dấu được tính vào độ phủ.' }] : []),
      { text: 'Hybrid kết hợp điểm từ vựng và ngữ nghĩa trên thang 0–1. Cosine gốc có thể âm. Nguồn được xếp hạng vẫn có thể dưới ngưỡng đánh dấu. Tỷ lệ tương đồng không phải xác suất đạo văn. Cần kiểm tra ngữ cảnh và trích dẫn.' },
    ],
  };
}

pdfMake.addVirtualFileSystem(fonts);
self.onunhandledrejection = () => self.postMessage(null);
self.onmessage = ({ data }) => {
  pdfMake.createPdf(documentDefinition(data)).getBlob(blob => self.postMessage(blob));
};
