import { useState, useEffect } from 'react';
import {
  BookOpen,
  Plus,
  Edit,
  Trash2,
  Search,
  RefreshCw,
  Database,
  FileText,
  AlertCircle,
  CheckCircle,
  Zap,
  Layers,
  GitBranch,
  Search as SearchIcon,
  BarChart3,
  Eye,
  Clock,
  Lightbulb,
} from 'lucide-react';
import Header from '@/components/layout/Header';
import Card from '@/components/common/Card';
import Button from '@/components/common/Button';
import Tabs from '@/components/common/Tabs';
import Modal from '@/components/common/Modal';
import { useKnowledgeStore } from '@/stores/useKnowledgeStore';
import type { KnowledgeItem } from '@/api/knowledge';
import clsx from 'clsx';
import { formatDateTime } from '@/utils/format';

function KnowledgeView() {
  const {
    items,
    total,
    stats,
    loading,
    error,
    successMessage,
    fetchStats,
    fetchItems,
    addItem,
    updateItem,
    deleteItem,
    testSearch,
    rebuildIndex,
    reloadKnowledgeBase,
    clearError,
    clearSuccess,
  } = useKnowledgeStore();

  const [activeTab, setActiveTab] = useState('manage');
  const [page, setPage] = useState(1);
  const [pageSize] = useState(10);
  const [selectedCategory, setSelectedCategory] = useState<string>('');
  const [searchKeyword, setSearchKeyword] = useState('');

  const [addModalOpen, setAddModalOpen] = useState(false);
  const [editModalOpen, setEditModalOpen] = useState(false);
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [viewModalOpen, setViewModalOpen] = useState(false);
  const [currentItem, setCurrentItem] = useState<KnowledgeItem | null>(null);

  const [formData, setFormData] = useState({
    title: '',
    content: '',
    category: 'financial_concepts',
    source: '',
  });
  const [formError, setFormError] = useState('');

  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<any>(null);
  const [searchLoading, setSearchLoading] = useState(false);

  const categories: { value: string; label: string; count?: number }[] = [
    { value: 'financial_concepts', label: '财务概念' },
    { value: 'regulations', label: '法规政策' },
    { value: 'audit_methods', label: '审计方法' },
    { value: 'report_templates', label: '报告模板' },
    { value: 'risk_indicators', label: '风险指标' },
    { value: 'other', label: '其他' },
  ];

  useEffect(() => {
    fetchStats();
  }, []);

  useEffect(() => {
    fetchItems({
      page,
      page_size: pageSize,
      category: selectedCategory || undefined,
      keyword: searchKeyword || undefined,
    });
  }, [page, pageSize, selectedCategory, searchKeyword]);

  // 成功提示自动消失
  useEffect(() => {
    if (successMessage) {
      const timer = setTimeout(() => {
        clearSuccess();
      }, 3000);
      return () => clearTimeout(timer);
    }
  }, [successMessage]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchItems({
      page: 1,
      page_size: pageSize,
      category: selectedCategory || undefined,
      keyword: searchKeyword || undefined,
    });
  };

  const openAddModal = () => {
    setFormData({
      title: '',
      content: '',
      category: 'financial_concepts',
      source: '',
    });
    setFormError('');
    setAddModalOpen(true);
  };

  const openEditModal = (item: KnowledgeItem) => {
    setCurrentItem(item);
    setFormData({
      title: item.title,
      content: item.content,
      category: item.category,
      source: item.source || '',
    });
    setFormError('');
    setEditModalOpen(true);
  };

  const openViewModal = (item: KnowledgeItem) => {
    setCurrentItem(item);
    setViewModalOpen(true);
  };

  const handleViewToEdit = () => {
    if (!currentItem) return;
    setViewModalOpen(false);
    setTimeout(() => {
      openEditModal(currentItem);
    }, 200);
  };

  const openDeleteModal = (item: KnowledgeItem) => {
    setCurrentItem(item);
    setDeleteModalOpen(true);
  };

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');

    if (!formData.title.trim()) {
      setFormError('请输入知识标题');
      return;
    }
    if (!formData.content.trim()) {
      setFormError('请输入知识内容');
      return;
    }

    const success = await addItem(formData);
    if (success) {
      setTimeout(() => {
        setAddModalOpen(false);
        fetchStats();
        fetchItems({
          page,
          page_size: pageSize,
          category: selectedCategory || undefined,
          keyword: searchKeyword || undefined,
        });
      }, 800);
    } else {
      setFormError(error || '添加失败');
    }
  };

  const handleEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');

    if (!formData.title.trim()) {
      setFormError('请输入知识标题');
      return;
    }
    if (!formData.content.trim()) {
      setFormError('请输入知识内容');
      return;
    }

    if (!currentItem) return;

    const success = await updateItem(currentItem.id, formData);
    if (success) {
      setTimeout(() => {
        setEditModalOpen(false);
        fetchStats();
        fetchItems({
          page,
          page_size: pageSize,
          category: selectedCategory || undefined,
          keyword: searchKeyword || undefined,
        });
      }, 800);
    } else {
      setFormError(error || '更新失败');
    }
  };

  const handleDelete = async () => {
    if (!currentItem) return;
    const success = await deleteItem(currentItem.id);
    if (success) {
      setDeleteModalOpen(false);
      fetchStats();
      fetchItems({
        page,
        page_size: pageSize,
        category: selectedCategory || undefined,
        keyword: searchKeyword || undefined,
      });
    }
  };

  const handleTestSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;

    setSearchLoading(true);
    setSearchResults(null);

    const results = await testSearch(searchQuery, 5);
    setSearchResults(results);
    setSearchLoading(false);
  };

  const handleRebuildIndex = async () => {
    await rebuildIndex();
    fetchStats();
  };

  const handleReload = async () => {
    await reloadKnowledgeBase();
    fetchStats();
    fetchItems({
      page,
      page_size: pageSize,
      category: selectedCategory || undefined,
      keyword: searchKeyword || undefined,
    });
  };

  const totalPages = Math.ceil(total / pageSize);

  const getCategoryLabel = (cat: string) => {
    if (!cat) return '未分类';
    if (cat === 'uploaded_file') return '上传文档';
    const found = categories.find((c) => c.value === cat);
    return found ? found.label : cat;
  };

  const getCategoryCountLabel = (cat: any) => {
    // 兼容两种返回格式：{name, count} 和 {category, count}
    const name = cat.name || cat.category || '未知';
    return getCategoryLabel(name);
  };

  // 隐藏服务器绝对路径，仅展示文件名/通用来源标签
  const displaySource = (source?: string) => {
    if (!source) return '-';
    if (source === 'uploaded_file') return '上传文档';
    const hasPath = source.includes('\\') || source.includes('/');
    if (hasPath) {
      const parts = source.split(/[\\/]/).filter(Boolean);
      return parts[parts.length - 1] || '用户上传';
    }
    return source;
  };

  const getScore = (item: any, type: string) => {
    if (type === 'vector') return item.similarity ?? item.vector_score ?? item.score ?? 0;
    if (type === 'keyword') return item.keyword_score ?? item.score ?? 0;
    if (type === 'hybrid') return item.hybrid_score ?? item.similarity ?? item.score ?? 0;
    if (type === 'rerank') return item.score ?? item.similarity ?? 0;
    return item.score ?? 0;
  };

  return (
    <div className="flex flex-col h-full">
      <Header title="知识库管理" subtitle="管理审计知识库内容，优化检索质量" />

      {/* 知识库用途说明 */}
      <div className="mx-6 mt-4">
        <div className="bg-gradient-to-r from-primary-50 to-violet-50 border border-primary-100 rounded-xl p-4 sm:p-5">
          <div className="flex items-start gap-3 sm:gap-4">
            <div className="w-10 h-10 sm:w-12 sm:h-12 rounded-xl bg-gradient-to-br from-primary-500 to-violet-500 flex items-center justify-center flex-shrink-0 shadow-md">
              <Lightbulb className="w-5 h-5 sm:w-6 sm:h-6 text-white" />
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="text-base sm:text-lg font-semibold text-slate-800 mb-2">知识库有什么用？</h3>
              <p className="text-sm text-slate-600 leading-relaxed mb-3">
                知识库是系统的智能检索组件，存储财务专业知识、法规政策、审计方法等内容，
                为智能对话和报告生成提供专业知识支撑，让分析结果更准确、更专业。
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 sm:gap-3">
                <div className="flex items-center gap-2 text-xs sm:text-sm text-slate-600">
                  <div className="w-1.5 h-1.5 rounded-full bg-primary-500 flex-shrink-0" />
                  <span>支撑智能对话回答</span>
                </div>
                <div className="flex items-center gap-2 text-xs sm:text-sm text-slate-600">
                  <div className="w-1.5 h-1.5 rounded-full bg-violet-500 flex-shrink-0" />
                  <span>辅助报告生成质量</span>
                </div>
                <div className="flex items-center gap-2 text-xs sm:text-sm text-slate-600">
                  <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 flex-shrink-0" />
                  <span>统一专业术语标准</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* 全局操作反馈 */}
      {successMessage && (
        <div className="mx-6 mt-4">
          <div className="flex items-center gap-2 p-3 text-sm text-emerald-600 bg-emerald-50 rounded-lg border border-emerald-200">
            <CheckCircle className="w-4 h-4 flex-shrink-0" />
            <span>{successMessage}</span>
          </div>
        </div>
      )}

      {error && (
        <div className="mx-6 mt-4">
          <div className="flex items-center justify-between p-3 text-sm text-red-600 bg-red-50 rounded-lg border border-red-200">
            <div className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span>{error}</span>
            </div>
            <button onClick={clearError} className="text-red-400 hover:text-red-600">
              ×
            </button>
          </div>
        </div>
      )}

      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        <Tabs
          tabs={[
            { key: 'manage', label: '知识管理', icon: <BookOpen className="w-4 h-4" /> },
            { key: 'retrieval', label: '检索测试', icon: <Search className="w-4 h-4" /> },
            { key: 'overview', label: '概览统计', icon: <Database className="w-4 h-4" /> },
          ]}
          activeKey={activeTab}
          onChange={setActiveTab}
        />

        {activeTab === 'manage' && (
          <div className="space-y-4">
            {/* 统计概览卡片 */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <Card
                className="p-4 sm:p-5 relative overflow-hidden group cursor-pointer hover:shadow-card-hover transition-all duration-300"
                onClick={() => setActiveTab('overview')}
              >
                {/* 装饰性渐变背景 */}
                <div className="absolute top-0 right-0 w-16 h-16 sm:w-20 sm:h-20 rounded-bl-full bg-primary-50/60 opacity-70 -mr-3 -mt-3 sm:-mr-4 sm:-mt-4" />
                <div className="relative">
                  {/* 图标 + 标签 */}
                  <div className="flex items-center justify-between mb-2 sm:mb-3">
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 sm:w-9 sm:h-9 rounded-lg bg-gradient-to-br from-primary-400 to-primary-600 flex items-center justify-center shadow-md">
                        <BookOpen className="w-4 h-4 sm:w-5 sm:h-5 text-white" />
                      </div>
                      <p className="text-xs sm:text-sm text-slate-500 font-medium">知识条目</p>
                    </div>
                  </div>
                  {/* 数值 */}
                  <p className="text-2xl sm:text-3xl font-bold text-primary-600">
                    {stats?.total_items || 0}
                  </p>
                  {/* 进度条 + 说明 */}
                  <div className="mt-2 sm:mt-3">
                    <div className="flex items-center justify-between mb-1.5">
                      <span className="text-xs text-slate-400">全部分类</span>
                      <span className="text-xs font-semibold text-primary-600">{categories.length} 类</span>
                    </div>
                    <div className="h-1.5 sm:h-2 rounded-full overflow-hidden bg-primary-100">
                      <div className="h-full bg-primary-500 rounded-full" style={{ width: '100%' }} />
                    </div>
                  </div>
                </div>
              </Card>

              <Card
                className="p-4 sm:p-5 relative overflow-hidden group cursor-pointer hover:shadow-card-hover transition-all duration-300"
                onClick={() => setActiveTab('overview')}
              >
                {/* 装饰性渐变背景 */}
                <div className="absolute top-0 right-0 w-16 h-16 sm:w-20 sm:h-20 rounded-bl-full bg-emerald-50/60 opacity-70 -mr-3 -mt-3 sm:-mr-4 sm:-mt-4" />
                <div className="relative">
                  {/* 图标 + 标签 */}
                  <div className="flex items-center justify-between mb-2 sm:mb-3">
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 sm:w-9 sm:h-9 rounded-lg bg-gradient-to-br from-emerald-400 to-emerald-600 flex items-center justify-center shadow-md">
                        <FileText className="w-4 h-4 sm:w-5 sm:h-5 text-white" />
                      </div>
                      <p className="text-xs sm:text-sm text-slate-500 font-medium">文档块数</p>
                    </div>
                  </div>
                  {/* 数值 */}
                  <p className="text-2xl sm:text-3xl font-bold text-emerald-600">
                    {stats?.total_chunks || stats?.document_chunks || 0}
                  </p>
                  {/* 进度条 + 说明 */}
                  <div className="mt-2 sm:mt-3">
                    <div className="flex items-center justify-between mb-1.5">
                      <span className="text-xs text-slate-400">向量化进度</span>
                      <span className="text-xs font-semibold text-emerald-600">已完成</span>
                    </div>
                    <div className="h-1.5 sm:h-2 rounded-full overflow-hidden bg-emerald-100">
                      <div className="h-full bg-emerald-500 rounded-full" style={{ width: '100%' }} />
                    </div>
                  </div>
                </div>
              </Card>

              <Card
                className="p-4 sm:p-5 relative overflow-hidden group cursor-pointer hover:shadow-card-hover transition-all duration-300"
                onClick={() => setActiveTab('overview')}
              >
                {/* 装饰性渐变背景 */}
                <div className="absolute top-0 right-0 w-16 h-16 sm:w-20 sm:h-20 rounded-bl-full bg-violet-50/60 opacity-70 -mr-3 -mt-3 sm:-mr-4 sm:-mt-4" />
                <div className="relative">
                  {/* 图标 + 标签 */}
                  <div className="flex items-center justify-between mb-2 sm:mb-3">
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 sm:w-9 sm:h-9 rounded-lg bg-gradient-to-br from-violet-400 to-violet-600 flex items-center justify-center shadow-md">
                        <Layers className="w-4 h-4 sm:w-5 sm:h-5 text-white" />
                      </div>
                      <p className="text-xs sm:text-sm text-slate-500 font-medium">向量维度</p>
                    </div>
                  </div>
                  {/* 数值 */}
                  <p className="text-2xl sm:text-3xl font-bold text-violet-600">
                    {stats?.vector_dimension || stats?.dimension || '-'}
                  </p>
                  {/* 进度条 + 说明 */}
                  <div className="mt-2 sm:mt-3">
                    <div className="flex items-center justify-between mb-1.5">
                      <span className="text-xs text-slate-400">索引状态</span>
                      <span className="text-xs font-semibold text-violet-600">
                        {stats?.index_built ? '已就绪' : '待构建'}
                      </span>
                    </div>
                    <div className="h-1.5 sm:h-2 rounded-full overflow-hidden bg-violet-100">
                      <div className="h-full bg-violet-500 rounded-full" style={{ width: stats?.index_built ? '100%' : '0%' }} />
                    </div>
                  </div>
                </div>
              </Card>
            </div>

            <Card className="p-5 bg-gradient-to-r from-slate-50/50 to-white">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <form onSubmit={handleSearch} className="flex items-center gap-3 flex-1 max-w-xl">
                  <div className="relative flex-1">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                    <input
                      type="text"
                      value={searchKeyword}
                      onChange={(e) => setSearchKeyword(e.target.value)}
                      placeholder="搜索知识..."
                      className="w-full pl-10 pr-4 py-2.5 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 text-sm shadow-sm transition-all placeholder:text-slate-400"
                    />
                  </div>
                  <select
                    value={selectedCategory}
                    onChange={(e) => {
                      setSelectedCategory(e.target.value);
                      setPage(1);
                    }}
                    className="px-3 py-2.5 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 text-sm bg-white shadow-sm transition-all cursor-pointer"
                  >
                    <option value="">全部分类</option>
                    {(Array.isArray(stats?.categories) && (stats.categories as any[]).length
                      ? (stats.categories as any[])
                          .map((c) => ({ value: c.category ?? '', count: c.count ?? 0 }))
                          .filter((c) => c.value)
                      : categories.filter((c) => c.value)
                    ).map((cat) => (
                      <option key={cat.value} value={cat.value}>
                        {getCategoryLabel(cat.value)}{(cat.count || cat.count === 0) && Array.isArray(stats?.categories) ? `（${cat.count}）` : ''}
                      </option>
                    ))}
                  </select>
                </form>
                <div className="flex items-center gap-3">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={handleReload}
                    leftIcon={<RefreshCw className={clsx('w-4 h-4', loading && 'animate-spin')} />}
                  >
                    刷新
                  </Button>
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={openAddModal}
                    leftIcon={<Plus className="w-4 h-4" />}
                    className="shadow-md shadow-primary-500/20"
                  >
                    添加知识
                  </Button>
                </div>
              </div>
            </Card>

            <Card className="overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="bg-gradient-to-r from-slate-50 to-slate-100/50 border-b-2 border-slate-200">
                    <tr>
                      <th className="text-left px-6 py-4 text-sm font-semibold text-slate-600">
                        标题
                      </th>
                      <th className="text-left px-6 py-4 text-sm font-semibold text-slate-600">
                        分类
                      </th>
                      <th className="text-left px-6 py-4 text-sm font-semibold text-slate-600">
                        来源
                      </th>
                      <th className="text-right px-6 py-4 text-sm font-semibold text-slate-600">
                        操作
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {loading ? (
                      <tr>
                        <td colSpan={4} className="px-6 py-16 text-center text-slate-400">
                          <RefreshCw className="w-6 h-6 animate-spin mx-auto mb-2 text-primary-500" />
                          <p className="text-sm">加载中...</p>
                        </td>
                      </tr>
                    ) : items.length === 0 ? (
                      <tr>
                        <td colSpan={4} className="px-6 py-16 text-center">
                          <div className="w-16 h-16 mx-auto mb-3 rounded-2xl bg-slate-50 flex items-center justify-center">
                            <FileText className="w-8 h-8 text-slate-300" />
                          </div>
                          <p className="text-sm text-slate-400">暂无知识条目</p>
                        </td>
                      </tr>
                    ) : (
                      items.map((item, index) => (
                        <tr
                          key={String(item.id)}
                          className={clsx(
                            'group transition-all duration-200 cursor-pointer border-l-2 border-l-transparent hover:border-l-primary-500 hover:bg-primary-50/40 hover:shadow-inner-soft',
                            index % 2 === 0 ? 'bg-white' : 'bg-slate-50/30'
                          )}
                          onClick={() => openViewModal(item)}
                        >
                          <td className="px-6 py-5">
                            <p className="text-sm font-semibold text-slate-800 truncate max-w-md">
                              {item.title}
                            </p>
                            <p className="text-xs text-slate-400 truncate max-w-md mt-1 line-clamp-1">
                              {item.content?.substring?.(0, 100)}...
                            </p>
                          </td>
                          <td className="px-6 py-5">
                            <span className="inline-flex items-center px-2.5 py-1 text-xs font-medium text-primary-700 bg-primary-50 border border-primary-100 rounded-md whitespace-nowrap">
                              {getCategoryLabel(item.category)}
                            </span>
                          </td>
                          <td className="px-6 py-5">
                            <p className="text-xs text-slate-500">{displaySource(item.source)}</p>
                          </td>
                          <td className="px-6 py-5 text-right" onClick={(e) => e.stopPropagation()}>
                            <div className="inline-flex items-center justify-end gap-0.5 bg-slate-100/50 rounded-lg p-0.5 opacity-60 group-hover:opacity-100 transition-opacity">
                              <button
                                onClick={() => openViewModal(item)}
                                className="p-1.5 text-slate-400 hover:text-primary-600 hover:bg-white hover:shadow-sm rounded-md transition-all"
                                title="查看详情"
                              >
                                <Eye className="w-4 h-4" />
                              </button>
                              <button
                                onClick={() => openEditModal(item)}
                                className="p-1.5 text-slate-400 hover:text-primary-600 hover:bg-white hover:shadow-sm rounded-md transition-all"
                                title="编辑"
                              >
                                <Edit className="w-4 h-4" />
                              </button>
                              <button
                                onClick={() => openDeleteModal(item)}
                                className="p-1.5 text-slate-400 hover:text-red-600 hover:bg-red-50 hover:shadow-sm rounded-md transition-all"
                                title="删除"
                              >
                                <Trash2 className="w-4 h-4" />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>

              {totalPages > 1 && (
                <div className="flex items-center justify-between px-6 py-4 border-t border-slate-200 bg-slate-50/50">
                  <p className="text-sm text-slate-500">
                    共 <span className="font-semibold text-slate-700">{total}</span> 条，第 <span className="font-semibold text-slate-700">{page}</span> / {totalPages} 页
                  </p>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => setPage(Math.max(1, page - 1))}
                      disabled={page === 1}
                    >
                      上一页
                    </Button>
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => setPage(Math.min(totalPages, page + 1))}
                      disabled={page === totalPages}
                    >
                      下一页
                    </Button>
                  </div>
                </div>
              )}
            </Card>
          </div>
        )}

        {activeTab === 'retrieval' && (
          <div className="space-y-4">
            <Card className="p-5 bg-gradient-to-r from-slate-50/50 to-white">
              <form onSubmit={handleTestSearch} className="space-y-4">
                <div className="flex items-center gap-3">
                  <div className="relative flex-1">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                    <input
                      type="text"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder="输入测试查询，例如：什么是流动比率？"
                      className="w-full pl-10 pr-4 py-2.5 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 text-sm shadow-sm transition-all placeholder:text-slate-400"
                    />
                  </div>
                  <Button
                    type="submit"
                    variant="primary"
                    size="sm"
                    leftIcon={<Zap className="w-4 h-4" />}
                    loading={searchLoading}
                    className="shadow-md shadow-primary-500/20"
                  >
                    测试检索
                  </Button>
                </div>
              </form>
            </Card>

            {searchResults && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* 1. 纯向量检索 */}
                <Card className="p-5 hover:shadow-card-hover transition-all duration-300">
                  <div className="flex items-center gap-3 mb-4">
                    <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-400 to-blue-600 flex items-center justify-center shadow-lg shadow-blue-500/30 flex-shrink-0">
                      <Layers className="w-4 h-4 text-white" />
                    </div>
                    <h4 className="text-sm font-semibold text-slate-800">纯向量检索</h4>
                    <span className="ml-auto px-2 py-0.5 text-xs font-medium text-blue-700 bg-blue-50 rounded-full">
                      {searchResults.vector_only?.length || 0} 条
                    </span>
                  </div>
                  <div className="space-y-2.5 max-h-96 overflow-y-auto">
                    {searchResults.vector_only?.map((item: any, idx: number) => (
                      <div key={`v-${idx}`} className="p-3 bg-slate-50 rounded-lg border-l-2 border-l-blue-400 hover:scale-[1.01] hover:shadow-sm transition-all duration-200">
                        <div className="flex items-center justify-between mb-1">
                          <p className="text-sm font-medium text-slate-700">{item.title}</p>
                          <span className="text-xs font-bold text-blue-600 font-mono bg-blue-100/60 px-1.5 py-0.5 rounded">
                            {getScore(item, 'vector').toFixed(4)}
                          </span>
                        </div>
                        <p className="text-xs text-slate-500 line-clamp-2 leading-relaxed">{item.content}</p>
                      </div>
                    ))}
                    {(!searchResults.vector_only || searchResults.vector_only.length === 0) && (
                      <div className="text-center py-6">
                        <Search className="w-8 h-8 mx-auto mb-2 text-slate-300" />
                        <p className="text-sm text-slate-400">无匹配结果</p>
                      </div>
                    )}
                  </div>
                </Card>

                {/* 2. 关键词检索 */}
                <Card className="p-5 hover:shadow-card-hover transition-all duration-300">
                  <div className="flex items-center gap-3 mb-4">
                    <div className="w-8 h-8 rounded-full bg-gradient-to-br from-amber-400 to-amber-600 flex items-center justify-center shadow-lg shadow-amber-500/30 flex-shrink-0">
                      <SearchIcon className="w-4 h-4 text-white" />
                    </div>
                    <h4 className="text-sm font-semibold text-slate-800">关键词检索</h4>
                    <span className="ml-auto px-2 py-0.5 text-xs font-medium text-amber-700 bg-amber-50 rounded-full">
                      {searchResults.keyword_only?.length || 0} 条
                    </span>
                  </div>
                  <div className="space-y-2.5 max-h-96 overflow-y-auto">
                    {searchResults.keyword_only?.map((item: any, idx: number) => (
                      <div key={`k-${idx}`} className="p-3 bg-amber-50/50 rounded-lg border-l-2 border-l-amber-400 hover:scale-[1.01] hover:shadow-sm transition-all duration-200">
                        <div className="flex items-center justify-between mb-1">
                          <p className="text-sm font-medium text-slate-700">{item.title}</p>
                          <span className="text-xs font-bold text-amber-600 font-mono bg-amber-100/60 px-1.5 py-0.5 rounded">
                            {getScore(item, 'keyword').toFixed(4)}
                          </span>
                        </div>
                        <p className="text-xs text-slate-500 line-clamp-2 leading-relaxed">{item.content}</p>
                      </div>
                    ))}
                    {(!searchResults.keyword_only || searchResults.keyword_only.length === 0) && (
                      <div className="text-center py-6">
                        <SearchIcon className="w-8 h-8 mx-auto mb-2 text-slate-300" />
                        <p className="text-sm text-slate-400">无匹配结果</p>
                      </div>
                    )}
                  </div>
                </Card>

                {/* 3. 混合检索 */}
                <Card className="p-5 hover:shadow-card-hover transition-all duration-300">
                  <div className="flex items-center gap-3 mb-4">
                    <div className="w-8 h-8 rounded-full bg-gradient-to-br from-emerald-400 to-emerald-600 flex items-center justify-center shadow-lg shadow-emerald-500/30 flex-shrink-0">
                      <GitBranch className="w-4 h-4 text-white" />
                    </div>
                    <h4 className="text-sm font-semibold text-slate-800">混合检索</h4>
                    <span className="ml-auto px-2 py-0.5 text-xs font-medium text-emerald-700 bg-emerald-50 rounded-full">
                      {searchResults.final_results?.length || searchResults.hybrid_results?.length || 0} 条
                    </span>
                  </div>
                  <div className="space-y-2.5 max-h-96 overflow-y-auto">
                    {(searchResults.final_results || searchResults.hybrid_results || [])?.map((item: any, idx: number) => (
                      <div key={`h-${idx}`} className="p-3 bg-emerald-50/50 rounded-lg border-l-2 border-l-emerald-400 hover:scale-[1.01] hover:shadow-sm transition-all duration-200">
                        <div className="flex items-center justify-between mb-1">
                          <p className="text-sm font-medium text-slate-700">{item.title}</p>
                          <span className="text-xs font-bold text-emerald-600 font-mono bg-emerald-100/60 px-1.5 py-0.5 rounded">
                            {getScore(item, 'hybrid').toFixed(4)}
                          </span>
                        </div>
                        <p className="text-xs text-slate-500 line-clamp-2 leading-relaxed">{item.content}</p>
                      </div>
                    ))}
                    {(!searchResults.final_results && !searchResults.hybrid_results) || 
                    ((searchResults.final_results?.length || searchResults.hybrid_results?.length || 0) === 0) && (
                      <div className="text-center py-6">
                        <GitBranch className="w-8 h-8 mx-auto mb-2 text-slate-300" />
                        <p className="text-sm text-slate-400">无匹配结果</p>
                      </div>
                    )}
                  </div>
                </Card>

                {/* 4. 混合检索 + 重排序 */}
                <Card className="p-5 hover:shadow-card-hover transition-all duration-300">
                  <div className="flex items-center gap-3 mb-4">
                    <div className="w-8 h-8 rounded-full bg-gradient-to-br from-violet-400 to-violet-600 flex items-center justify-center shadow-lg shadow-violet-500/30 flex-shrink-0">
                      <BarChart3 className="w-4 h-4 text-white" />
                    </div>
                    <h4 className="text-sm font-semibold text-slate-800">混合检索 + 重排序</h4>
                    <span className="ml-auto px-2 py-0.5 text-xs font-medium text-violet-700 bg-violet-50 rounded-full">
                      {searchResults.reranked_results?.length || searchResults.final_results?.length || 0} 条
                    </span>
                  </div>
                  <div className="space-y-2.5 max-h-96 overflow-y-auto">
                    {(searchResults.reranked_results || searchResults.final_results || [])?.map((item: any, idx: number) => (
                      <div key={`r-${idx}`} className="p-3 bg-violet-50/50 rounded-lg border-l-2 border-l-violet-400 hover:scale-[1.01] hover:shadow-sm transition-all duration-200">
                        <div className="flex items-center justify-between mb-1">
                          <p className="text-sm font-medium text-slate-700">{item.title}</p>
                          <span className="text-xs font-bold text-violet-600 font-mono bg-violet-100/60 px-1.5 py-0.5 rounded">
                            {getScore(item, 'rerank').toFixed(4)}
                          </span>
                        </div>
                        <p className="text-xs text-slate-500 line-clamp-2 leading-relaxed">{item.content}</p>
                      </div>
                    ))}
                    {(!searchResults.reranked_results && !searchResults.final_results) ||
                    ((searchResults.reranked_results?.length || searchResults.final_results?.length || 0) === 0) && (
                      <div className="text-center py-6">
                        <BarChart3 className="w-8 h-8 mx-auto mb-2 text-slate-300" />
                        <p className="text-sm text-slate-400">无匹配结果</p>
                      </div>
                    )}
                  </div>
                </Card>
              </div>
            )}
          </div>
        )}

        {activeTab === 'overview' && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Card className="relative overflow-hidden p-6 hover:shadow-card-hover transition-all duration-300">
                <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-primary-400 to-primary-600" />
                <div className="flex items-center gap-4">
                  <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-primary-400 to-primary-600 flex items-center justify-center flex-shrink-0 shadow-lg shadow-primary-500/30">
                    <BookOpen className="w-7 h-7 text-white" />
                  </div>
                  <div>
                    <p className="text-3xl font-bold text-slate-900 tracking-tight">
                      {stats?.total_items || 0}
                    </p>
                    <p className="text-sm text-slate-500">知识条目</p>
                  </div>
                </div>
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-primary-100">
                  <div className="h-full w-[45%] bg-gradient-to-r from-primary-400 to-primary-500 rounded-r-full" />
                </div>
              </Card>

              <Card className="relative overflow-hidden p-6 hover:shadow-card-hover transition-all duration-300">
                <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-emerald-400 to-emerald-600" />
                <div className="flex items-center gap-4">
                  <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-emerald-400 to-emerald-600 flex items-center justify-center flex-shrink-0 shadow-lg shadow-emerald-500/30">
                    <FileText className="w-7 h-7 text-white" />
                  </div>
                  <div>
                    <p className="text-3xl font-bold text-slate-900 tracking-tight">
                      {stats?.total_chunks || stats?.document_chunks || 0}
                    </p>
                    <p className="text-sm text-slate-500">文档块数</p>
                  </div>
                </div>
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-emerald-100">
                  <div className="h-full w-[65%] bg-gradient-to-r from-emerald-400 to-emerald-500 rounded-r-full" />
                </div>
              </Card>

              <Card className="relative overflow-hidden p-6 hover:shadow-card-hover transition-all duration-300">
                <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-violet-400 to-violet-600" />
                <div className="flex items-center gap-4">
                  <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-violet-400 to-violet-600 flex items-center justify-center flex-shrink-0 shadow-lg shadow-violet-500/30">
                    <Database className="w-7 h-7 text-white" />
                  </div>
                  <div>
                    <p className="text-3xl font-bold text-slate-900 tracking-tight">
                      {stats?.vector_dimension || stats?.dimension || 0}
                    </p>
                    <p className="text-sm text-slate-500">向量维度</p>
                  </div>
                </div>
                <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-violet-100">
                  <div className="h-full w-[85%] bg-gradient-to-r from-violet-400 to-violet-500 rounded-r-full" />
                </div>
              </Card>
            </div>

            <Card className="p-6">
              <div className="flex items-center justify-between mb-5">
                <div>
                  <h4 className="text-base font-semibold text-slate-800">分类分布</h4>
                  <p className="text-xs text-slate-500 mt-0.5">各分类知识条目数量统计</p>
                </div>
                <div className="flex items-center gap-2">
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={handleRebuildIndex}
                    leftIcon={<RefreshCw className={clsx('w-4 h-4', loading && 'animate-spin')} />}
                    loading={loading}
                  >
                    重建索引
                  </Button>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                {stats?.categories?.map((cat: any, idx: number) => {
                  const count = cat.count || 0;
                  const total = stats?.total_items || 1;
                  const percentage = Math.round((count / total) * 100);
                  return (
                    <div key={idx} className="p-4 bg-gradient-to-br from-slate-50 to-white rounded-xl border border-slate-100 hover:border-primary-200 hover:shadow-sm transition-all">
                      <div className="flex items-center justify-between mb-2">
                        <p className="text-sm font-semibold text-slate-700">{getCategoryCountLabel(cat)}</p>
                        <p className="text-xl font-bold text-primary-600">{cat.count}</p>
                      </div>
                      <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-gradient-to-r from-primary-400 to-primary-500 rounded-full transition-all duration-500"
                          style={{ width: `${Math.min(percentage, 100)}%` }}
                        />
                      </div>
                      <p className="text-xs text-slate-400 mt-1.5 text-right">{percentage}%</p>
                    </div>
                  );
                })}
                {(!stats?.categories || stats.categories.length === 0) && (
                  <div className="col-span-full text-center py-8">
                    <Database className="w-10 h-10 mx-auto mb-2 text-slate-300" />
                    <p className="text-sm text-slate-400">暂无分类数据</p>
                  </div>
                )}
              </div>
            </Card>
          </div>
        )}
      </div>

      {/* 添加知识弹窗 */}
      <Modal open={addModalOpen} onClose={() => setAddModalOpen(false)} title="添加知识" size="lg">
        <form onSubmit={handleAdd} className="space-y-5">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">标题</label>
            <input
              type="text"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              placeholder="输入知识标题"
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 text-sm shadow-sm transition-all placeholder:text-slate-400"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">分类</label>
            <select
              value={formData.category}
              onChange={(e) => setFormData({ ...formData, category: e.target.value })}
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 text-sm bg-white shadow-sm transition-all cursor-pointer"
            >
              {categories.map((cat) => (
                <option key={cat.value} value={cat.value}>
                  {cat.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">内容</label>
            <textarea
              value={formData.content}
              onChange={(e) => setFormData({ ...formData, content: e.target.value })}
              placeholder="输入知识内容..."
              rows={8}
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 text-sm shadow-sm transition-all resize-none placeholder:text-slate-400"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">来源（可选）</label>
            <input
              type="text"
              value={formData.source}
              onChange={(e) => setFormData({ ...formData, source: e.target.value })}
              placeholder="例如：企业会计准则第30号"
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 text-sm shadow-sm transition-all placeholder:text-slate-400"
            />
          </div>

          {formError && (
            <div className="flex items-center gap-2 p-3.5 text-sm text-red-600 bg-red-50 border border-red-100 rounded-lg">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span>{formError}</span>
            </div>
          )}

          <div className="flex items-center justify-end gap-2 pt-4 mt-4 border-t border-slate-100">
            <Button variant="secondary" size="sm" onClick={() => setAddModalOpen(false)}>
              取消
            </Button>
            <Button type="submit" variant="primary" size="sm" loading={loading} className="shadow-md shadow-primary-500/20">
              确认添加
            </Button>
          </div>
        </form>
      </Modal>

      {/* 编辑知识弹窗 */}
      <Modal open={editModalOpen} onClose={() => setEditModalOpen(false)} title="编辑知识" size="lg">
        <form onSubmit={handleEdit} className="space-y-5">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">标题</label>
            <input
              type="text"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              placeholder="输入知识标题"
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 text-sm shadow-sm transition-all placeholder:text-slate-400"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">分类</label>
            <select
              value={formData.category}
              onChange={(e) => setFormData({ ...formData, category: e.target.value })}
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 text-sm bg-white shadow-sm transition-all cursor-pointer"
            >
              {categories.map((cat) => (
                <option key={cat.value} value={cat.value}>
                  {cat.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">内容</label>
            <textarea
              value={formData.content}
              onChange={(e) => setFormData({ ...formData, content: e.target.value })}
              placeholder="输入知识内容..."
              rows={8}
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 text-sm shadow-sm transition-all resize-none placeholder:text-slate-400"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">来源（可选）</label>
            <input
              type="text"
              value={formData.source}
              onChange={(e) => setFormData({ ...formData, source: e.target.value })}
              placeholder="例如：企业会计准则第30号"
              className="w-full px-3 py-2.5 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-400 text-sm shadow-sm transition-all placeholder:text-slate-400"
            />
          </div>

          {formError && (
            <div className="flex items-center gap-2 p-3.5 text-sm text-red-600 bg-red-50 border border-red-100 rounded-lg">
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span>{formError}</span>
            </div>
          )}

          <div className="flex items-center justify-end gap-2 pt-4 mt-4 border-t border-slate-100">
            <Button variant="secondary" size="sm" onClick={() => setEditModalOpen(false)}>
              取消
            </Button>
            <Button type="submit" variant="primary" size="sm" loading={loading} className="shadow-md shadow-primary-500/20">
              确认修改
            </Button>
          </div>
        </form>
      </Modal>

      {/* 详情弹窗 */}
      <Modal open={viewModalOpen} onClose={() => setViewModalOpen(false)} title="知识详情" size="lg">
        {currentItem && (
          <div className="space-y-5">
            <div className="relative -mx-6 -mt-6 px-6 pt-6 pb-4 mb-2 overflow-hidden rounded-t-lg">
              <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-primary-400 via-primary-500 to-accent-500" />
              <h3 className="text-lg font-bold text-slate-900">{currentItem.title}</h3>
              <div className="flex flex-wrap items-center gap-3 mt-3">
                <span className="inline-flex items-center px-2.5 py-1 text-xs font-medium text-primary-700 bg-primary-50 border border-primary-100 rounded-full">
                  {getCategoryLabel(currentItem.category)}
                </span>
                {currentItem.source && (
                  <span className="text-xs text-slate-500 flex items-center gap-1">
                    <FileText className="w-3.5 h-3.5" />
                    {displaySource(currentItem.source)}
                  </span>
                )}
                {currentItem.created_at && (
                  <span className="text-xs text-slate-500 flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5" />
                    {formatDateTime(currentItem.created_at)}
                  </span>
                )}
              </div>
            </div>
            <div className="p-5 bg-gradient-to-br from-slate-50 to-white rounded-xl border border-slate-100 max-h-96 overflow-y-auto">
              <p className="text-sm text-slate-700 whitespace-pre-wrap leading-relaxed">
                {currentItem.content}
              </p>
            </div>
          </div>
        )}
        <div className="flex items-center justify-between pt-4 mt-4 border-t border-slate-100">
          <Button variant="secondary" size="sm" onClick={() => setViewModalOpen(false)}>
            关闭
          </Button>
          <Button variant="primary" size="sm" onClick={handleViewToEdit} leftIcon={<Edit className="w-4 h-4" />} className="shadow-md shadow-primary-500/20">
            编辑
          </Button>
        </div>
      </Modal>

      {/* 删除确认弹窗 */}
      <Modal open={deleteModalOpen} onClose={() => setDeleteModalOpen(false)} title="确认删除" size="sm">
        <div className="space-y-4">
          <div className="flex items-center gap-4 p-4 bg-gradient-to-br from-red-50 to-orange-50/50 rounded-xl border border-red-100">
            <div className="w-12 h-12 rounded-full bg-gradient-to-br from-red-400 to-red-600 flex items-center justify-center flex-shrink-0 shadow-lg shadow-red-500/30 animate-pulse-slow">
              <AlertCircle className="w-6 h-6 text-white" />
            </div>
            <div>
              <p className="text-sm font-semibold text-red-800">确认删除此知识条目？</p>
              <p className="text-xs text-red-600 mt-0.5">删除后无法恢复，请谨慎操作</p>
            </div>
          </div>
          {currentItem && (
            <div className="p-4 bg-slate-50 rounded-xl border border-slate-100">
              <p className="text-sm font-medium text-slate-700">{currentItem.title}</p>
              <p className="text-xs text-slate-500 mt-1 line-clamp-2">{currentItem.content}</p>
            </div>
          )}
          <div className="flex items-center justify-end gap-2 pt-2">
            <Button variant="secondary" size="sm" onClick={() => setDeleteModalOpen(false)}>
              取消
            </Button>
            <Button variant="danger" size="sm" onClick={handleDelete} loading={loading}>
              确认删除
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

export default KnowledgeView;
