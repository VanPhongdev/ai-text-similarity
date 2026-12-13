import { useEffect, useRef } from 'react';
import ReportWorker from './report.worker?worker';

function fileName(data) {
  const s = data.summary;
  const title = (s.ten_tap_tin_dau_vao || '').normalize('NFC').replace(/\.[^.]+$/, '')
    .replace(/[<>:"/\\|?*\s\u0000-\u001f]+/g, '_').slice(0, 85).replace(/[. _]+$/, '');
  const date = (s.ngay_hoan_thanh || s.ngay_tao || '').match(/^\d{4}-\d{2}-\d{2}/)?.[0];
  return ['BaoCaoTrungLap', title || 'VanBan', s.ma_lan_kiem_tra, date].filter(Boolean).join('_') + '.pdf';
}

// Load the bundled fonts only on a valid report. Subsequent exports work offline.
export function usePdfExport(data) {
  const current = useRef(null);
  useEffect(() => {
    if (!data) return;
    try {
      const worker = new ReportWorker();
      current.current = worker;
      worker.onerror = () => {
        worker.terminate();
        current.current = null;
      };
    } catch {
      // Retry on demand. Other report formats stay available.
    }
    return () => {
      current.current?.terminate();
      current.current = null;
    };
  }, [data]);

  function generate(signal) {
    return new Promise((resolve, reject) => {
      const worker = current.current ??= new ReportWorker();
      const finish = blob => {
        worker.onmessage = worker.onerror = worker.onmessageerror = null;
        signal.removeEventListener('abort', abort);
        if (blob instanceof Blob && blob.size) {
          resolve(blob);
        } else {
          worker.terminate();
          current.current = null;
          reject(signal.reason || new Error('Không tạo được PDF. Hãy thử lại hoặc tải bản HTML.'));
        }
      };
      const abort = () => finish(null);
      worker.onmessage = event => finish(event.data);
      worker.onerror = worker.onmessageerror = abort;
      signal.addEventListener('abort', abort, { once: true });
      worker.postMessage(data);
    });
  }

  return data && { short: 'PDF', label: 'Tải báo cáo PDF', name: fileName(data), generate };
}
