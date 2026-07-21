import { useState } from 'react';
import { Building2, Mail, User as UserIcon, Lock, CheckCircle, AlertCircle } from 'lucide-react';
import Header from '@/components/layout/Header';
import Card from '@/components/common/Card';
import Button from '@/components/common/Button';
import Tabs from '@/components/common/Tabs';
import { useAuthStore } from '@/stores/useAuthStore';

function ProfileView() {
  const { user, updateProfile, changePassword, loading, error, clearError } = useAuthStore();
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

  const displayName = user?.nickname || user?.username || '用户';
  const initial = displayName.charAt(0).toUpperCase();

  // 处理基本信息提交
  const handleProfileSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setProfileSuccess(false);
    setProfileError('');
    clearError();

    // 前端校验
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

    // 前端校验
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

  return (
    <div className="min-h-full">
      <Header title="个人中心" />

      <div className="p-4 md:p-6 max-w-3xl mx-auto space-y-6">
        {/* 用户信息概览卡片 */}
        <Card>
          <Card.Body>
            <div className="flex items-center gap-4">
              <div className="w-16 h-16 rounded-full bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center flex-shrink-0 shadow-lg">
                <span className="text-white text-2xl font-semibold">{initial}</span>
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
            </div>
          </Card.Body>
        </Card>

        {/* Tabs 切换区 */}
        <Card>
          <Card.Header className="pb-0">
            <Tabs
              tabs={[
                { key: 'profile', label: '基本信息', icon: <UserIcon className="w-4 h-4" /> },
                { key: 'password', label: '修改密码', icon: <Lock className="w-4 h-4" /> },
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
          </Card.Body>
        </Card>
      </div>
    </div>
  );
}

export default ProfileView;
