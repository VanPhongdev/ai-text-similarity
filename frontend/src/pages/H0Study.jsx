import { useState } from 'react';
import { FileText, TextSelect, GitMerge, ListOrdered, Highlighter, ScanText } from 'lucide-react';
import { Page, Panel, Tabs } from '../components/ui';
import trial from './ai05.json';
import { calibration, performance } from './study.json';
import './study.css';

const pct = n => number(n * 100) + '%';
const number = (n, digits = 2) => n.toLocaleString('vi-VN', { maximumFractionDigits: digits, minimumFractionDigits: digits });
const positive = trial.tp + trial.fn;
const negative = trial.fp + trial.tn;
const sources = {
  tf: ['scikit-learn · TF-IDF', 'https://scikit-learn.org/stable/modules/feature_extraction.html#tfidf-term-weighting'],
  cos: ['scikit-learn · Cosine', 'https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html'],
  e5: ['Thẻ mô hình E5-Small', 'https://huggingface.co/intfloat/multilingual-e5-small'],
  paper: ['Wang và cộng sự (2024) · Multilingual E5 Text Embeddings: A Technical Report', 'https://arxiv.org/abs/2402.05672'],
};

function Reference({ id }) {
  const [name, url] = sources[id];
  return <a href={url} target="_blank" rel="noreferrer">{name}</a>;
}

function Pipeline({ profile: p }) {
  return <Panel title="Từ văn bản đến kết quả">
    <ol className="study-flow">
      <li><FileText /><b>Văn bản</b><small>Chuẩn hóa NFC và tách câu</small></li>
      <li><TextSelect /><b>Chia đoạn</b><small>Cửa sổ và vị trí ký tự</small></li>
      <li className="study-branches">
        <div><b>TF-IDF</b><small>Cosine từ vựng</small></div>
        <div><b>E5-Small</b><small>Cosine ngữ nghĩa</small></div>
      </li>
      <li><GitMerge /><b>Hybrid</b><small>Kết hợp trên cùng cặp đoạn</small></li>
      <li><ListOrdered /><b>Xếp hạng</b><small>MaxP theo phiên bản · Top 5</small></li>
      <li><Highlighter /><b>Đánh dấu</b><small>Điểm đạt ngưỡng</small></li>
      <li><ScanText /><b>Kết quả</b><small>Độ phủ M2 và nguồn khớp</small></li>
    </ol>
    <p className="study-note">Hai nhánh chấm cùng một cặp đoạn. Trọng số từ vựng là {p.alpha * 100}%, ngữ nghĩa là {(1 - p.alpha) * 100}%.</p>
  </Panel>;
}

function Settings({ profile: p }) {
  return <div className="study-columns">
    <Panel title="Cấu hình đang dùng">
      <dl className="study-list">
        {[
          ['Mô hình', p.model], ['Vector', p.dimension + ' chiều · L2'],
          ['Trọng số từ vựng α', number(p.alpha)], ['Ngưỡng đánh dấu τ', number(p.threshold, 4)],
          ['Số nguồn tối đa mỗi câu', '5 phiên bản'],
        ].map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}
      </dl>
      <details><summary>Thông số đầy đủ</summary>
        <p>τ = {String(p.threshold).replace('.', ',')} · {p.version}</p>
        <p>Phiên bản mô hình {p.revision}</p>
        <p>Tiền tố truy vấn “{p.query}” và nguồn “{p.passage}”. Lấy trung bình theo mặt nạ chú ý rồi chuẩn hóa L2.</p>
      </details>
    </Panel>
    <Panel title="Cửa sổ trên văn bản dài">
      <p>Minh họa cách chia một câu dài theo token nội dung.</p>
      <div className="study-window" aria-label="Các cửa sổ liên tiếp">
        <div>Văn bản đã chuẩn hóa</div>
        <div><b>1 – {p.budget}</b><b>{p.budget + 1} – {2 * p.budget}</b><b>Phần cuối</b></div>
      </div>
      <p>Tối đa <b>{p.budget} token</b> nội dung mỗi cửa sổ, chồng lấn <b>{p.overlap} token</b>. Giới hạn {p.limit} token tính cả tiền tố và ký hiệu đặc biệt.</p>
      <p className="study-note">Khoảng ký tự [đầu, cuối) liên kết cửa sổ với câu gốc. Ranh giới thực tế có thể sớm hơn để ưu tiên dấu câu.</p>
    </Panel>
  </div>;
}

const formulas = [
  ['TF-IDF', <>w<sub>t,d</sub> = tf<sub>t,d</sub> [1 + ln((1 + N) / (1 + df<sub>t</sub>))]</>,
    'tf là số lần từ t xuất hiện trong đoạn d. N là số phiên bản nguồn đủ điều kiện, df là số phiên bản chứa t. Fit theo phiên bản, sau đó chuẩn hóa vector L2.', 'tf'],
  ['Cosine từ vựng', <>L = (x · y) / (‖x‖ ‖y‖)</>,
    'x và y là vector TF-IDF của cửa sổ kiểm tra và đoạn nguồn. Góc càng nhỏ, từ vựng càng gần nhau. Vector rỗng cho điểm 0.', 'cos'],
  ['Cosine ngữ nghĩa', <>S = e<sub>q</sub> · e<sub>p</sub></>,
    'Hai vector E5 đã chuẩn hóa L2 biểu diễn truy vấn q và đoạn nguồn p. Tích vô hướng cho biết mức gần nhau về nghĩa.', 'e5'],
  ['Kết hợp Hybrid', <>H = αL + (1 − α) max(0, S)</>,
    'α là trọng số từ vựng. Phần ngữ nghĩa được chặn dưới tại 0 trước khi kết hợp, không lấy điểm từ hai đoạn khác nhau.'],
  ['Xếp hạng nguồn', <>H<sub>v</sub> = max<sub>q ∈ câu, p ∈ v</sub> H(q, p)</>,
    'Với từng câu, xét các cặp cửa sổ q của câu và đoạn p thuộc phiên bản v. Giữ điểm cao nhất mỗi phiên bản rồi xếp tối đa 5 nguồn.'],
  ['Đánh dấu', <>max<sub>p</sub> H(q, p) ≥ τ</>,
    'τ là ngưỡng đã hiệu chỉnh. Chỉ cửa sổ q đạt ngưỡng mới góp vào vùng đánh dấu, kể cả khi một câu có nhiều cửa sổ.'],
  ['Độ phủ ký tự', <>M2 = 100 × |C ∩ (⋃ A<sub>i</sub>)| / |C|</>,
    'C là tập vị trí ký tự NFC ngoài khoảng trắng của đầu vào. Aᵢ là vùng đạt ngưỡng. Hợp các vùng giúp mỗi vị trí chỉ được tính một lần.'],
];

function Method({ profile }) {
  return <>
    <Pipeline profile={profile} />
    <Settings profile={profile} />
    <Panel title="Công thức đối chiếu">
      <div className="study-formulas">{formulas.map(([title, expression, description, id]) =>
        <article key={title}><h3>{title}</h3><div>{expression}</div><p>{description}</p>
          <small>{id ? <Reference id={id} /> : 'Quy tắc áp dụng trong dự án'}</small>
        </article>)}</div>
    </Panel>
  </>;
}

function hintProps(hint) {
  return {
    tabIndex: 0, 'aria-description': hint,
    onKeyDown: event => {
      if (event.key === 'Escape') event.currentTarget.dataset.dismissed = 'true';
    },
    onFocus: event => delete event.currentTarget.dataset.dismissed,
    onMouseEnter: event => delete event.currentTarget.dataset.dismissed,
  };
}

function Matrix() {
  const cells = [
    ['tp', 'Phát hiện đúng', 'Văn bản dương được đánh dấu.'],
    ['fn', 'Bỏ sót', 'Văn bản dương không được đánh dấu.'],
    ['fp', 'Báo nhầm', 'Văn bản âm vẫn bị đánh dấu.'],
    ['tn', 'Loại đúng', 'Văn bản âm không bị đánh dấu.'],
  ];
  return <Panel title="Ma trận nhầm lẫn">
    <p>Hàng là nhãn chuẩn, cột là dự đoán.</p>
    <table className="study-matrix">
      <caption className="sr-only">Số văn bản theo nhãn và dự đoán</caption>
      <thead><tr><th>Nhãn</th><th scope="col">Dương</th><th scope="col">Âm</th></tr></thead>
      <tbody>{['Dương', 'Âm'].map((label, i) => <tr key={label}>
        <th scope="row">{label}</th>
        {cells.slice(i * 2, i * 2 + 2).map(([key, name, hint]) =>
          <td key={key} data-kind={key} {...hintProps(hint)}>
            <strong>{trial[key]}</strong>{key.toUpperCase()} · {name}
          </td>)}
      </tr>)}</tbody>
    </table>
    <p>Dương khi có ít nhất một vùng đạt ngưỡng.</p>
  </Panel>;
}

function Bar({ label, value, color = 1, hint, display = pct(value) }) {
  return <div className="study-bar" {...hintProps(hint)}>
    <span>{label}</span>
    <span aria-hidden="true"><i style={{ width: (value * 100) + '%', background: 'var(--chart-' + color + ')' }} /></span>
    <b>{display}</b>
  </div>;
}

function Outcomes() {
  return <>
    <div className="study-kpis">
      {[
        ['precision', 'Precision', 'Tỷ lệ đúng trong số văn bản được báo dương.'],
        ['recall', 'Recall', 'Tỷ lệ phát hiện trong số văn bản dương.'],
        ['f1', 'F1-score', 'Trung bình điều hòa của Precision và Recall.'],
        ['accuracy', 'Accuracy', 'Tỷ lệ phân loại đúng trên toàn bộ tập.'],
      ].map(([key, title, detail]) => <div className="panel" key={key} data-metric={key}>
        <h2>{title}</h2><strong>{pct(trial[key])}</strong><p>{detail}</p>
      </div>)}
    </div>
    <div className="study-columns">
      <Matrix />
      <Panel title="Khả năng tìm đúng nguồn">
        <p>Ít nhất một nguồn đúng trong K vị trí đầu · {positive} truy vấn có nguồn chuẩn.</p>
        <div className="study-retrieval">
          {[1, 3, 5].map(k => {
            const value = trial['hit' + k];
            return <Bar key={k} label={'Hit@' + k} value={value}
              hint={Math.round(value * positive) + '/' + positive + ' truy vấn có nguồn đúng trong top ' + k} />;
          })}
        </div>
        <p>Thang 0–100% · Xếp hạng trên {trial.sources} nguồn nghiên cứu.</p>
        <div className="study-mrr"><strong>{number(trial.reciprocal_rank, 4)}</strong>
          <span><b>MRR</b> · Trung bình nghịch đảo thứ hạng của nguồn đúng đầu tiên.</span>
        </div>
      </Panel>
    </div>
    <div className="study-alert">
      <b>Chưa đạt mục tiêu FPR ≤ {trial.target_fpr * 100}%</b>
      <span>Báo nhầm {trial.fp}/{negative} văn bản âm ({pct(trial.fpr)}). Bỏ sót {trial.fn}/{positive} văn bản dương ({pct(trial.fnr)}).</span>
    </div>
    <div className="study-columns">
      <Panel title="Phân bố nhãn">
        <div className="study-distribution">
          <div role="img" aria-label={positive + ' dương, ' + negative + ' âm'}
            style={{ '--positive': (positive / trial.n * 100) + '%' }}><strong>{trial.n}</strong></div>
          <div><b>{positive} dương</b> · {pct(positive / trial.n)}<br /><b>{negative} âm</b> · {pct(negative / trial.n)}</div>
        </div>
      </Panel>
      <Panel title="Chất lượng vùng đánh dấu">
        <p><b>F1 ký tự · {pct(trial.char_f1)}</b></p>
        <p>Đối chiếu vị trí ký tự trên toàn tập theo cách tính micro.</p>
        <p><b>MAE độ phủ · {number(trial.absolute_error_pp)} điểm phần trăm</b></p>
        <p>Trung bình sai lệch tuyệt đối giữa tỷ lệ M2 và tỷ lệ chuẩn từng văn bản.</p>
      </Panel>
    </div>
    <p>Nhãn tạm thời được tác giả chấp thuận, chưa kiểm duyệt độc lập. Mức tương đồng không xác định hành vi đạo văn.</p>
  </>;
}

const methods = {
  B: 'TF-IDF', E: 'E5 nguyên khối', F0: 'E5 · 400/0', F1: 'E5 · 400/50',
  G: 'Hybrid MiniLM', H0: 'Hybrid E5 · 400/0', H1: 'Hybrid E5 · 400/50',
};

function Comparison() {
  const [metric, setMetric] = useState('fpr');
  const second = metric === 'fpr' ? 'FPR' : 'Recall';
  return <Panel title="So sánh phương pháp">
    <p>Hiệu chỉnh · {calibration.n} truy vấn, 24 nguồn. Mỗi truy vấn được đánh giá trên phần dữ liệu tách riêng khi chọn tham số.</p>
    <div className="study-legend" data-metric={metric}>
      <span>F1-score</span><span>{second}</span>
      <label>So với <select value={metric} onChange={e => setMetric(e.target.value)}>
        <option value="fpr">FPR</option><option value="recall">Recall</option>
      </select></label>
    </div>
    {Object.entries(calibration.models).map(([id, row]) =>
      <div className="study-group" key={id} data-model={id}>
        <b>{methods[id]}{id === 'H0' && ' (H0)'}</b>
        <div>{[['F1', row.f1, 1], [second, row[metric], metric === 'fpr' ? 3 : 2]].map(([label, value, color]) =>
          <Bar key={label} label={label} value={value} color={color} hint={methods[id] + ' · ' + label + ' ' + pct(value)} />)}</div>
      </div>)}
    <p className="study-note">Thang 0–100%. F1 và Recall càng cao càng tốt, FPR càng thấp càng tốt. Ký hiệu 400/50 chỉ cửa sổ 400 token với 50 token chồng lấn.</p>
  </Panel>;
}

function Analysis() {
  return <>
    <div className="study-analysis">
      <Comparison />
      <div className="sci-stack">
        <Panel title="Vì sao chọn H0?">
          <p>H0 đạt F1 {pct(calibration.models.H0.f1)} và FPR {pct(calibration.models.H0.fpr)} trên tập hiệu chỉnh. Hybrid MiniLM báo nhầm ít hơn nhưng có F1 thấp hơn một chút.</p>
          <p>Với E5, chia cửa sổ giúp giảm mất nội dung do giới hạn token. Chồng lấn 50 token không cải thiện F1 trong phép so sánh này.</p>
          <details><summary>Trọng số và ngưỡng</summary>
            <p>Kiểm định chéo lồng nhau với 3 phần ngoài. Ưu tiên F1 lớp dương khi FPR ≤ {trial.target_fpr * 100}%. Khi hòa, ưu tiên ít báo nhầm rồi ngưỡng cao hơn. Trọng số từ vựng 0,25 được chọn ở cả ba phần. Ngưỡng được ước lượng lại trên tập hiệu chỉnh và khóa trước đánh giá cuối.</p>
          </details>
        </Panel>
        <Panel title="Thời gian theo độ dài">
          <p>Trung vị sau làm nóng · 3 lần mỗi mức.</p>
          <div className="study-speed">
            {Object.entries(performance.medianMs).map(([length, ms]) =>
              <Bar key={length} label={Number(length).toLocaleString('vi-VN')} display={number(ms / 1000, 3) + ' s'} value={ms / 5000}
                hint={length + ' đơn vị · ' + number(ms) + ' ms'} color={2} />)}
          </div>
          <p>Độ dài tính theo cụm ký tự cách nhau bởi khoảng trắng. Thang 0–5 giây.</p>
          <details><summary>Điều kiện đo hiệu năng</summary>
            <p>AI-05 · Kho A+ · CPU i5-1135G7, 2 luồng PyTorch. Đo từ tiền xử lý đến kết quả trong bộ nhớ, chưa gồm mạng, đọc tệp và ghi dữ liệu. Mẫu đo nhỏ và có nội dung giao nhau.</p>
          </details>
        </Panel>
      </div>
    </div>
    <Panel title="Đối chứng hậu kiểm trên cùng kho A+">
      <p>F1 cấp văn bản · {trial.n} truy vấn đã được đánh giá · {trial.sources} nguồn. Mỗi phương pháp dùng ngưỡng riêng.</p>
      <div className="study-posthoc">
        {/* REVISION-02 · comparison.csv, Final. Chỉ dùng số liệu gộp. */}
        {[['TF-IDF', 0.8641975308641975], ['E5-Small', 0.8888888888888888], ['Hybrid', trial.f1]].map(([label, value]) =>
          <Bar key={label} label={label} value={value} color={label === 'Hybrid' ? 2 : 1}
            hint={label + ' · F1 ' + pct(value)} />)}
      </div>
      <p>Hai đối chứng được bổ sung sau AI-05. Khoảng tin cậy 95% của cả hai chênh lệch F1 đều chứa 0.
        Chưa đủ bằng chứng kết luận Hybrid vượt trội.</p>
    </Panel>
    <Panel title="Đọc kết quả đúng phạm vi">
      <details><summary>Hiệu chỉnh và đánh giá cuối</summary>
        <p>Hai tập tách theo họ nguồn. AI-03 dùng {calibration.n} truy vấn để chọn cấu hình. AI-05 đánh giá một lần trên {trial.n} truy vấn khác với 740 bản trích Wikipedia và 24 nguồn nghiên cứu. Kho vận hành ban đầu có {trial.operational} nguồn gồm 740 bản trích và 10 bài tạp chí. Số liệu ở đây không đo kho hiện tại.</p>
      </details>
      <details><summary>Sai số và khả năng tìm nguồn</summary>
        <p>Đánh giá cuối có FPR {pct(trial.fpr)} trên {negative} văn bản âm, độ đặc hiệu {pct(trial.specificity)} và tỷ lệ bỏ sót {pct(trial.fnr)} trên {positive} văn bản dương. Số báo nhầm vượt mức cho phép một trường hợp.</p>
        <p>Hit@3 đạt {pct(trial.hit3)} chỉ đảm bảo có nguồn đúng trong ba vị trí đầu. Quyết định đánh dấu còn phụ thuộc điểm và ngưỡng. MRR càng gần 1 thì nguồn đúng đầu tiên thường xếp càng cao.</p>
      </details>
      <details><summary>Giới hạn khi diễn giải</summary>
        <p>Quy mô nhỏ và nhãn chưa được kiểm duyệt độc lập. Văn bản cùng chủ đề có thể chia sẻ thuật ngữ. Cần đọc lại ngữ cảnh, vùng đánh dấu và nguồn trích dẫn trước khi kết luận.</p>
      </details>
      <details><summary>Tài liệu khoa học và kỹ thuật</summary>
        {Object.keys(sources).map(id => <p key={id}><Reference id={id} /></p>)}
        <p>Tham số, quy tắc đánh dấu và độ phủ là lựa chọn của dự án. Nguồn số liệu gồm bảng so sánh hiệu chỉnh AI-03 và báo cáo đánh giá, hiệu năng AI-05.</p>
      </details>
    </Panel>
  </>;
}

export default function H0Study({ profile }) {
  const [tab, change] = useState(0);
  return <div className="science sci-stack study">
    <Page title="Phương pháp & đánh giá"
      description={['Quy trình đối chiếu theo đoạn và cách tính độ phủ văn bản.',
        'Đánh giá cuối đã khóa · ' + trial.n + ' văn bản · ' + trial.sources + ' nguồn · ' + trial.version,
        'So sánh trên tập hiệu chỉnh và phân tích hiệu năng sau khi làm nóng.'][tab]}
      actions={<span className="study-id">Hybrid · Mã cấu hình H0</span>} />
    <Tabs name="Phương pháp và đánh giá" labels={['Quy trình & công thức', 'Kết quả thực nghiệm', 'Phân tích & diễn giải']}
      shortLabels={['Quy trình', 'Kết quả', 'Phân tích']} active={tab} change={change}>
      <div className="sci-stack study-content" key={tab}>
        {tab === 0 ? <Method profile={profile} /> : tab === 1 ? <Outcomes /> : <Analysis />}
      </div>
    </Tabs>
  </div>;
}
