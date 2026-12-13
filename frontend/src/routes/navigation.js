import { Activity, BarChart3, ClipboardList, FilePlus2, FolderOpen, History, House, Shield, UserRound } from 'lucide-react';

export const userPages = [
  ['/trang-chu', 'Trang chủ', House],
  ['/kiem-tra-moi', 'Kiểm tra mới', FilePlus2],
  ['/ket-qua', 'Kết quả', BarChart3],
  ['/lich-su', 'Lịch sử', History],
  ['/bao-cao', 'Báo cáo', ClipboardList],
];
export const adminPages = [
  ['/quan-tri', 'Tổng quan quản trị', Shield],
  ['/quan-ly-kho', 'Quản lý kho', FolderOpen],
  ['/phuong-phap-danh-gia', 'Phương pháp và đánh giá', Activity],
  ['/tai-khoan', 'Hồ sơ quản trị', UserRound],
];


const pageNames = new Map([
  ...userPages, ...adminPages,
  ['/dang-nhap', 'Đăng nhập'], ['/dang-ky', 'Đăng ký'],
  ['/kiem-tra-moi', 'Kiểm tra văn bản'], ['/ket-qua', 'Kết quả đối chiếu'],
  ['/lich-su', 'Lịch sử kiểm tra'], ['/bao-cao', 'Báo cáo phân tích'],
  ['/phuong-phap-danh-gia', 'Phương pháp & đánh giá'],
]);

export function pageName(pathname, role) {
  if (pathname === '/tai-khoan') return role === 'admin' ? 'Hồ sơ quản trị' : 'Tài khoản';
  return pageNames.get(pathname);
}
