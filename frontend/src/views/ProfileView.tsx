import { useState, useEffect, useRef } from 'react';
import { Building2, Mail, User as UserIcon, Lock, CheckCircle, AlertCircle, Database, Trash2, UserX, FileText, MessageSquare, BarChart3, Upload, LogOut, Info, Camera } from 'lucide-react';
import Header from '@/components/layout/Header';
import Card from '@/components/common/Card';
import Button from '@/components/common/Button';
import Tabs from '@/components/common/Tabs';
import Modal from '@/components/common/Modal';
import { useAuthStore } from '@/stores/useAuthStore';
import { useUploadStore } from '@/stores/useUploadStore';
import { useNavigate, Link } from 'react-router-dom';

function ProfileView() {
  const { user, updateProfile, changePassword, loading, error, clearError, getUserDataStats, clearUserData, deleteAccount, logout } = useAuthStore();
  const { reset: resetUpload } = useUploadStore();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('profile');

  // 基本信息表单状态
  const [username, setUsername] = useState(user?.username || '');
  const [nickname, setNickname] = useState(user?.nickname || '');
  const [company, setCompany] = useState(user?.company || '');
  const [profileSuccess, setProfileSuccess] = useState(false);
  const [profileError, setProfileError] = useState('');

  // 修改密码表单状态
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [passwordSuccess, setPasswordSuccess] = useState(false);
  const [passwordError, setPasswordError] = useState('');

  // 数据管理状态
  const [dataStats, setDataStats] = useState<{
    task_count: number;
    file_count: number;
    report_count: number;
    conversation_count: number;
    message_count: number;
  } | null>(null);
  const [statsLoading, setStatsLoading] = useState(false);

  // 确认弹窗状态
  const [clearDataModalOpen, setClearDataModalOpen] = useState(false);
  const [deleteAccountModalOpen, setDeleteAccountModalOpen] = useState(false);
  const [confirmText, setConfirmText] = useState('');
  const [actionLoading, setActionLoading] = useState(false);
  const [actionError, setActionError] = useState('');

  const fileInputRef = useRef<HTMLInputElement>(null);
  const [avatarUploading, setAvatarUploading] = useState(false);
  const [avatarError, setAvatarError] = useState('');

  const displayName = user?.nickname || user?.username || '用户';
  const initial = displayName.charAt(0).toUpperCase();

  // 处理头像上传
  const handleAvatarUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setAvatarError('');

    // 文件类型校验
    if (!file.type.startsWith('image/')) {
      setAvatarError('请选择图片文件');
      return;
    }

    // 文件大小校验（最大 2MB）
    if (file.size > 2 * 1024 * 1024) {
      setAvatarError('图片大小不能超过 2MB');
      return;
    }

    setAvatarUploading(true);
    try {
      // 转 base64
      const reader = new FileReader();
      reader.onload = async (event) => {
        const base64 = event.target?.result as string;
        const success = await updateProfile({
          avatar_url: base64,
        });
        if (success) {
          setProfileSuccess(true);
          setTimeout(() => setProfileSuccess(false), 3000);
        } else {
          setAvatarError(error || '头像上传失败');
        }
        setAvatarUploading(false);
      };
      reader.onerror = () => {
        setAvatarError('图片读取失败');
        setAvatarUploading(false);
      };
      reader.readAsDataURL(file);
    } catch {
      setAvatarError('头像上传失败');
      setAvatarUploading(false);
    }

    // 清空 input，允许重复选择同一文件
    e.target.value = '';
  };

  // 加载数据统计
  useEffect(() => {
    if (activeTab === 'data') {
      loadDataStats();
    }
  }, [activeTab]);

  const loadDataStats = async () => {
    setStatsLoading(true);
    const stats = await getUserDataStats();
    if (stats) {
      setDataStats(stats);
    }
    setStatsLoading(false);
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  // 处理基本信息提交
  const handleProfileSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setProfileSuccess(false);
    setProfileError('');
    clearError();

    if (!username.trim()) {
      setProfileError('用户名不能为空');
      return;
    }
    if (username.length < 3 || username.length > 20) {
      setProfileError('用户名长度需在 3-20 个字符之间');
      return;
    }

    const success = await updateProfile({
      username: username.trim(),
      nickname: nickname.trim() || undefined,
      company: company.trim() || undefined,
    });

    if (success) {
      setProfileSuccess(true);
      setTimeout(() => setProfileSuccess(false), 3000);
    } else {
      setProfileError(error || '更新失败');
    }
  };

  // 处理密码修改提交
  const handlePasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setPasswordSuccess(false);
    setPasswordError('');
    clearError();

    if (!oldPassword) {
      setPasswordError('请输入当前密码');
      return;
    }
    if (!newPassword) {
      setPasswordError('请输入新密码');
      return;
    }
    if (newPassword.length < 6) {
      setPasswordError('新密码长度至少 6 位');
      return;
    }
    if (newPassword !== confirmPassword) {
      setPasswordError('两次输入的新密码不一致');
      return;
    }

    const success = await changePassword(oldPassword, newPassword);

    if (success) {
      setPasswordSuccess(true);
      setOldPassword('');
      setNewPassword('');
      setConfirmPassword('');
      setTimeout(() => setPasswordSuccess(false), 3000);
    } else {
      setPasswordError(error || '修改失败');
    }
  };

  // 清空用户数据
  const handleClearData = async () => {
    if (confirmText !== '确认清空') {
      setActionError('请输入"确认清空"以继续');
      return;
    }
    setActionLoading(true);
    setActionError('');
    const success = await clearUserData();
    setActionLoading(false);
    if (success) {
      setClearDataModalOpen(false);
      setConfirmText('');
      resetUpload();
      loadDataStats();
    } else {
      setActionError(error || '清空失败');
    }
  };

  // 注销账号
  const handleDeleteAccount = async () => {
    if (confirmText !== '确认注销') {
      setActionError('请输入"确认注销"以继续');
      return;
    }
    setActionLoading(true);
    setActionError('');
    const success = await deleteAccount();
    setActionLoading(false);
    if (success) {
      setDeleteAccountModalOpen(false);
      setConfirmText('');
      resetUpload();
      navigate('/login');
    } else {
      setActionError(error || '注销失败');
    }
  };

  const statItems = dataStats ? [
    { label: '分析任务', value: dataStats.task_count, icon: BarChart3, color: 'text-blue-500 bg-blue-50' },
    { label: '上传文件', value: dataStats.file_count, icon: Upload, color: 'text-emerald-500 bg-emerald-50' },
    { label: '生成报告', value: dataStats.report_count, icon: FileText, color: 'text-violet-500 bg-violet-50' },
    { label: '对话会话', value: dataStats.conversation_count, icon: MessageSquare, color: 'text-amber-500 bg-amber-50' },
  ] : [];

  return (
    <div className="h-full flex flex-col">
      <Header title="个人中心" />

      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="p-4 md:p-6 max-w-3xl mx-auto space-y-6">
        {/* 用户信息概览卡片 */}
        <Card>
          <Card.Body>
            <div className="flex items-center gap-4">
              <div className="relative group flex-shrink-0">
                {user?.avatar_url ? (
                  <img
                    src={user.avatar_url}
                    alt={displayName}
                    className="w-16 h-16 rounded-full object-cover shadow-lg"
                  />
                ) : (
                  <div className="w-16 h-16 rounded-full bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center shadow-lg">
                    <span className="text-white text-2xl font-semibold">{initial}</span>
                  </div>
                )}
                {/* 头像上传按钮 */}
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={avatarUploading}
                  className="absolute inset-0 w-full h-full rounded-full bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center disabled:cursor-not-allowed"
                  title="更换头像"
                >
                  <Camera className="w-6 h-6 text-white" />
                </button>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/*"
                  onChange={handleAvatarUpload}
                  className="hidden"
                />
              </div>
              <div className="flex-1 min-w-0">
                <h2 className="text-xl font-semibold text-slate-900 truncate">{displayName}</h2>
                <div className="mt-1 flex items-center gap-4 text-sm text-slate-500">
                  {user?.email && (
                    <span className="flex items-center gap-1.5">
                      <Mail className="w-4 h-4" />
                      <span className="truncate">{user.email}</span>
                    </span>
                  )}
                  {(user?.company || company) && (
                    <span className="flex items-center gap-1.5">
                      <Building2 className="w-4 h-4" />
                      <span className="truncate">{user?.company || company}</span>
                    </span>
                  )}
                </div>
              </div>
              <Link
                to="/about"
                className="flex items-center gap-1.5 px-3 py-2 text-sm text-slate-500 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors flex-shrink-0"
              >
                <Info className="w-4 h-4" />
                <span className="hidden sm:inline">关于</span>
              </Link>
            </div>
            {avatarError && (
              <div className="mt-3 flex items-center gap-2 p-2 bg-red-50 border border-red-200 rounded-lg text-red-700 text-xs">
                <AlertCircle className="w-4 h-4 flex-shrink-0" />
                <span>{avatarError}</span>
              </div>
            )}
            <p className="mt-2 text-xs text-slate-400">
              点击头像可更换，支持 JPG/PNG 格式，最大 2MB
            </p>
          </Card.Body>
        </Card>

        {/* Tabs 切换区 */}
        <Card>
          <Card.Header className="pb-0">
            <Tabs
              tabs={[
                { key: 'profile', label: '基本信息', icon: <UserIcon className="w-4 h-4" /> },
                { key: 'password', label: '修改密码', icon: <Lock className="w-4 h-4" /> },
                { key: 'data', label: '数据管理', icon: <Database className="w-4 h-4" /> },
              ]}
              activeKey={activeTab}
              onChange={setActiveTab}
              variant="underline"
            />
          </Card.Header>
          <Card.Body>
            {/* 基本信息表单 */}
            {activeTab === 'profile' && (
              <form onSubmit={handleProfileSubmit} className="space-y-5">
                {profileSuccess && (
                  <div className="flex items-center gap-2 p-3 bg-green-50 border border-green-200 rounded-lg text-green-700 text-sm">
                    <CheckCircle className="w-5 h-5 flex-shrink-0" />
                    <span>资料更新成功</span>
                  </div>
                )}
                {profileError && (
                  <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                    <AlertCircle className="w-5 h-5 flex-shrink-0" />
                    <span>{profileError}</span>
                  </div>
                )}

                <div className="space-y-2">
                  <label className="block text-sm font-medium text-slate-700">
                    用户名 <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 transition-colors"
                    placeholder="请输入用户名"
                    maxLength={20}
                  />
                  <p className="text-xs text-slate-500">3-20 个字符，支持中英文、数字、下划线</p>
                </div>

                <div className="space-y-2">
                  <label className="block text-sm font-medium text-slate-700">昵称</label>
                  <input
                    type="text"
                    value={nickname}
                    onChange={(e) => setNickname(e.target.value)}
                    className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 transition-colors"
                    placeholder="请输入昵称（选填）"
                    maxLength={50}
                  />
                  <p className="text-xs text-slate-500">最多 50 个字符，用于展示的显示名称</p>
                </div>

                <div className="space-y-2">
                  <label className="block text-sm font-medium text-slate-700">邮箱</label>
                  <input
                    type="email"
                    value={user?.email || ''}
                    disabled
                    className="w-full px-3 py-2.5 border border-slate-200 rounded-lg text-sm bg-slate-50 text-slate-500 cursor-not-allowed"
                    placeholder="未设置邮箱"
                  />
                  <p className="text-xs text-slate-500">邮箱作为登录凭证，暂不支持修改</p>
                </div>

                <div className="space-y-2">
                  <label className="block text-sm font-medium text-slate-700">公司名称</label>
                  <input
                    type="text"
                    value={company}
                    onChange={(e) => setCompany(e.target.value)}
                    className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 transition-colors"
                    placeholder="请输入公司名称（选填）"
                    maxLength={100}
                  />
                  <p className="text-xs text-slate-500">最多 100 个字符</p>
                </div>

                <div className="pt-2">
                  <Button type="submit" loading={loading} size="md">
                    保存修改
                  </Button>
                </div>
              </form>
            )}

            {/* 修改密码表单 */}
            {activeTab === 'password' && (
              <form onSubmit={handlePasswordSubmit} className="space-y-5">
                {passwordSuccess && (
                  <div className="flex items-center gap-2 p-3 bg-green-50 border border-green-200 rounded-lg text-green-700 text-sm">
                    <CheckCircle className="w-5 h-5 flex-shrink-0" />
                    <span>密码修改成功</span>
                  </div>
                )}
                {passwordError && (
                  <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                    <AlertCircle className="w-5 h-5 flex-shrink-0" />
                    <span>{passwordError}</span>
                  </div>
                )}

                <div className="space-y-2">
                  <label className="block text-sm font-medium text-slate-700">
                    当前密码 <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="password"
                    value={oldPassword}
                    onChange={(e) => setOldPassword(e.target.value)}
                    className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 transition-colors"
                    placeholder="请输入当前密码"
                  />
                </div>

                <div className="space-y-2">
                  <label className="block text-sm font-medium text-slate-700">
                    新密码 <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 transition-colors"
                    placeholder="请输入新密码（至少 6 位）"
                  />
                  <p className="text-xs text-slate-500">密码长度至少 6 位</p>
                </div>

                <div className="space-y-2">
                  <label className="block text-sm font-medium text-slate-700">
                    确认新密码 <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 transition-colors"
                    placeholder="请再次输入新密码"
                  />
                </div>

                <div className="pt-2">
                  <Button type="submit" loading={loading} size="md">
                    修改密码
                  </Button>
                </div>
              </form>
            )}

            {/* 数据管理 */}
            {activeTab === 'data' && (
              <div className="space-y-6">
                {/* 数据统计 */}
                <div>
                  <h3 className="text-sm font-semibold text-slate-700 mb-3">我的数据统计</h3>
                  {statsLoading ? (
                    <div className="text-sm text-slate-500">加载中...</div>
                  ) : dataStats ? (
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                      {statItems.map((item, index) => (
                        <div key={index} className="p-4 bg-slate-50 rounded-xl">
                          <div className={`w-9 h-9 rounded-lg ${item.color} flex items-center justify-center mb-2`}>
                            <item.icon className="w-4 h-4" />
                          </div>
                          <p className="text-2xl font-bold text-slate-900">{item.value}</p>
                          <p className="text-xs text-slate-500 mt-0.5">{item.label}</p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-sm text-slate-500">暂无数据</div>
                  )}
                </div>

                {/* 分割线 */}
                <div className="border-t border-slate-100" />

                {/* 清空数据 */}
                <div className="space-y-3">
                  <div className="flex items-start gap-3">
                    <div className="w-10 h-10 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center flex-shrink-0">
                      <Trash2 className="w-5 h-5" />
                    </div>
                    <div className="flex-1">
                      <h4 className="text-sm font-semibold text-slate-800">清空所有数据</h4>
                      <p className="text-xs text-slate-500 mt-1">
                        删除所有上传的文件、分析任务、生成的报告和对话记录，保留您的账号信息。
                      </p>
                    </div>
                  </div>
                  <Button
                    variant="secondary"
                    size="sm"
                    className="text-amber-600 border-amber-200 hover:bg-amber-50 hover:border-amber-300"
                    onClick={() => {
                      setClearDataModalOpen(true);
                      setConfirmText('');
                      setActionError('');
                    }}
                  >
                    <Trash2 className="w-4 h-4" />
                    清空数据
                  </Button>
                </div>

                {/* 分割线 */}
                <div className="border-t border-slate-100" />

                {/* 退出登录 */}
                <div className="space-y-3">
                  <div className="flex items-start gap-3">
                    <div className="w-10 h-10 rounded-xl bg-slate-50 text-slate-600 flex items-center justify-center flex-shrink-0">
                      <LogOut className="w-5 h-5" />
                    </div>
                    <div className="flex-1">
                      <h4 className="text-sm font-semibold text-slate-800">退出登录</h4>
                      <p className="text-xs text-slate-500 mt-1">
                        退出当前账号，返回登录页面。您的数据将保留在服务器上。
                      </p>
                    </div>
                  </div>
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={handleLogout}
                  >
                    <LogOut className="w-4 h-4" />
                    退出登录
                  </Button>
                </div>

                {/* 分割线 */}
                <div className="border-t border-slate-100" />

                {/* 注销账号 */}
                <div className="space-y-3">
                  <div className="flex items-start gap-3">
                    <div className="w-10 h-10 rounded-xl bg-red-50 text-red-600 flex items-center justify-center flex-shrink-0">
                      <UserX className="w-5 h-5" />
                    </div>
                    <div className="flex-1">
                      <h4 className="text-sm font-semibold text-slate-800">注销账号</h4>
                      <p className="text-xs text-slate-500 mt-1">
                        永久删除您的账号和所有相关数据，此操作不可恢复，请谨慎操作。
                      </p>
                    </div>
                  </div>
                  <Button
                    variant="secondary"
                    size="sm"
                    className="text-red-600 border-red-200 hover:bg-red-50 hover:border-red-300"
                    onClick={() => {
                      setDeleteAccountModalOpen(true);
                      setConfirmText('');
                      setActionError('');
                    }}
                  >
                    <UserX className="w-4 h-4" />
                    注销账号
                  </Button>
                </div>
              </div>
            )}
          </Card.Body>
        </Card>
        </div>
      </div>

      {/* 清空数据确认弹窗 */}
      <Modal
        open={clearDataModalOpen}
        onClose={() => !actionLoading && setClearDataModalOpen(false)}
        title="确认清空数据"
        size="sm"
      >
        <div className="space-y-4">
          <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl">
            <div className="flex items-start gap-3">
              <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
              <div className="text-sm text-amber-800">
                <p className="font-medium">此操作将删除：</p>
                <ul className="mt-2 space-y-1 text-xs text-amber-700">
                  <li>• 所有分析任务和上传的文件</li>
                  <li>• 所有生成的报告和分析数据</li>
                  <li>• 所有对话记录</li>
                </ul>
                <p className="mt-2 font-medium">您的账号信息将被保留。</p>
              </div>
            </div>
          </div>

          {actionError && (
            <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span>{actionError}</span>
            </div>
          )}

          <div className="space-y-2">
            <label className="block text-sm font-medium text-slate-700">
              请输入 <span className="text-red-500 font-semibold">确认清空</span> 以继续
            </label>
            <input
              type="text"
              value={confirmText}
              onChange={(e) => setConfirmText(e.target.value)}
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-red-500/20 focus:border-red-500 transition-colors"
              placeholder="请输入确认清空"
              disabled={actionLoading}
            />
          </div>

          <div className="flex gap-3 pt-2">
            <Button
              variant="secondary"
              size="md"
              className="flex-1"
              onClick={() => setClearDataModalOpen(false)}
              disabled={actionLoading}
            >
              取消
            </Button>
            <Button
              variant="danger"
              size="md"
              className="flex-1"
              onClick={handleClearData}
              loading={actionLoading}
            >
              确认清空
            </Button>
          </div>
        </div>
      </Modal>

      {/* 注销账号确认弹窗 */}
      <Modal
        open={deleteAccountModalOpen}
        onClose={() => !actionLoading && setDeleteAccountModalOpen(false)}
        title="确认注销账号"
        size="sm"
      >
        <div className="space-y-4">
          <div className="p-4 bg-red-50 border border-red-200 rounded-xl">
            <div className="flex items-start gap-3">
              <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
              <div className="text-sm text-red-800">
                <p className="font-medium">此操作将永久删除：</p>
                <ul className="mt-2 space-y-1 text-xs text-red-700">
                  <li>• 您的账号和所有个人信息</li>
                  <li>• 所有分析任务和上传的文件</li>
                  <li>• 所有生成的报告和分析数据</li>
                  <li>• 所有对话记录</li>
                </ul>
                <p className="mt-2 font-medium">此操作不可恢复，请谨慎操作！</p>
              </div>
            </div>
          </div>

          {actionError && (
            <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span>{actionError}</span>
            </div>
          )}

          <div className="space-y-2">
            <label className="block text-sm font-medium text-slate-700">
              请输入 <span className="text-red-500 font-semibold">确认注销</span> 以继续
            </label>
            <input
              type="text"
              value={confirmText}
              onChange={(e) => setConfirmText(e.target.value)}
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-red-500/20 focus:border-red-500 transition-colors"
              placeholder="请输入确认注销"
              disabled={actionLoading}
            />
          </div>

          <div className="flex gap-3 pt-2">
            <Button
              variant="secondary"
              size="md"
              className="flex-1"
              onClick={() => setDeleteAccountModalOpen(false)}
              disabled={actionLoading}
            >
              取消
            </Button>
            <Button
              variant="danger"
              size="md"
              className="flex-1"
              onClick={handleDeleteAccount}
              loading={actionLoading}
            >
              确认注销
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

export default ProfileView;
