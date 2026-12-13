import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import { checkId } from './utils/format';
import { api } from './services/api';
import { Feedback, Page } from './components/ui';
import Shell from './layouts/AppShell';
import { AccountPage, AuthPage } from './pages/Account';
import { HistoryPage } from './pages/Checks';
import { Home, Submit } from './pages/Workspace';
import { Report, Results } from './pages/Results';
import { Admin, Methodology } from './pages/Admin';
import { Warehouse } from './pages/Warehouse';
import { pageName } from './routes/navigation';

function usePageNavigation(pathname, role) {
  const previous = useRef(pathname);
  useLayoutEffect(() => {
    const name = pageName(pathname, role);
    document.title = name ? name + ' | Similarity' : 'Similarity';
    // Only route changes reset focus. Keep queries, tabs and the reader in place.
    const changed = previous.current !== pathname;
    previous.current = pathname;
    if (!changed || !name) return;
    window.scrollTo(0, 0);
    const main = document.querySelector('main');
    main?.focus({ preventScroll: true });
    if (main?.id !== 'main' || pathname === '/ket-qua' || !main.animate
      || !window.matchMedia('(prefers-reduced-motion: no-preference)').matches) return;
    const motion = main.animate([
      { opacity: 0.65, transform: 'translateY(4px)' },
      { opacity: 1, transform: 'translateY(0)' },
    ], { duration: 200, easing: 'ease-out' });
    return () => motion.cancel();
  }, [pathname, role]);
}

export default function App() {
  const [session, setSession] = useState({ loading: true });
  const [selection, setSelection] = useState(null);
  const select = useCallback((id, result) => setSelection(id == null ? null : { id, result }), []);
  const historyView = useRef(null);
  const [draft, setDraft] = useState('');
  const navigate = useNavigate();
  const { pathname, search } = useLocation();
  usePageNavigation(pathname, session.account?.vai_tro);
  const params = new URLSearchParams(search);
  // Keep cross-links on the requested check even while its detail is in flight.
  const navId = ['/ket-qua', '/bao-cao'].includes(pathname) && params.has('id')
    ? checkId(params) : selection?.id;
  useEffect(() => {
    if (pathname !== '/ket-qua') {
      setSelection(current => current?.result ? { id: current.id } : current);
    }
  }, [pathname]);
  const reset = useCallback((account, notice) => {
    setSelection(null);
    setDraft('');
    historyView.current = null;
    setSession({ account, notice });
  }, []);
  const restore = useCallback(async () => {
    setSession({ loading: true });
    try { setSession({ account: await api('/me') }); }
    catch (error) { setSession(error.status === 401 ? {} : { error }); }
  }, []);
  useEffect(() => { restore(); }, [restore]);
  useEffect(() => {
    const expire = () => reset(null);
    window.addEventListener('session-expired', expire);
    return () => window.removeEventListener('session-expired', expire);
  }, [reset]);

  const exit = async () => {
    await api('/auth/logout', { method: 'POST' });
    reset(null);
    navigate('/dang-nhap', { replace: true });
  };

  if (session.loading || session.error) {
    return <main className="standalone"><Page title="Kiểm tra trùng lặp văn bản">
      <Feedback state={session} loading="Đang khôi phục phiên…" />
      {session.error && <button className="button" onClick={restore}>Thử lại</button>}
    </Page></main>;
  }
  const account = session.account;
  if (!account) {
    return <Routes>
      <Route path="/dang-nhap" element={<AuthPage key="login" onLogin={reset} notice={session.notice} />} />
      <Route path="/dang-ky" element={<AuthPage key="register" registration />} />
      <Route path="*" element={<Navigate to="/dang-nhap" replace />} />
    </Routes>;
  }
  const isAdmin = account.vai_tro === 'admin';
  const profile = <AccountPage account={account} onAccount={updated => setSession(current =>
    current.account === account ? { account: updated } : current)}
    onExit={exit} onPasswordChanged={() => {
      reset(null, 'Đã đổi mật khẩu thành công.');
    }} />;
  return <Shell selectedId={navId} key={account.ma_nguoi_dung} account={account} onExit={exit}>
    <Routes>
      {isAdmin ? <>
        <Route path="/quan-tri" element={<Admin account={account} />} />
        <Route path="/quan-ly-kho" element={<Warehouse />} />
        <Route path="/phuong-phap-danh-gia" element={<Methodology />} />
      </> : <>
        <Route path="/trang-chu" element={<Home selection={selection} select={select} draft={draft} setDraft={setDraft} />} />
        <Route path="/kiem-tra-moi" element={<Submit select={select} draft={draft} setDraft={setDraft} />} />
        <Route path="/ket-qua" element={<Results selection={selection} select={select} />} />
        <Route path="/lich-su" element={<HistoryPage savedView={historyView} owner={account.ma_nguoi_dung} selection={selection} select={select} />} />
        <Route path="/bao-cao" element={<Report selection={selection} select={select} />} />
      </>}
      <Route path="/tai-khoan" element={profile} />
      <Route path="*" element={<Navigate to={isAdmin ? '/quan-tri' : '/trang-chu'} replace />} />
    </Routes>
  </Shell>;
}
