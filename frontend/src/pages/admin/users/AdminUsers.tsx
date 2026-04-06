import { useNavigate } from '@tanstack/react-router'
import { useEffect, useMemo, useState } from 'react'
import { toast } from 'react-toastify'
import { fetchUsers as fetchUsersApi, deleteUser as deleteUserApi } from '../../../api/adminUserApi'
import { Role, User } from '../../../types/user'

const gradeLabels: Record<number, string> = {
    1: '中学1年',
    2: '中学2年',
    3: '中学3年',
    4: '高校1年',
    5: '高校2年',
    6: '高校3年',
    7: 'その他',
}

const avatarColors = [
    'bg-primary-fixed text-primary',
    'bg-secondary-fixed text-secondary',
    'bg-tertiary-fixed text-tertiary',
    'bg-slate-200 text-slate-600',
]

function getInitials(name: string): string {
    const parts = name.trim().split(/\s+/)
    if (parts.length >= 2) {
        return (parts[0][0] + parts[1][0]).toUpperCase()
    }
    return name.slice(0, 2).toUpperCase()
}

function formatDate(dateStr: string | null): string {
    if (!dateStr) return '—'
    const d = new Date(dateStr)
    return `${d.getFullYear()}/${String(d.getMonth() + 1).padStart(2, '0')}/${String(d.getDate()).padStart(2, '0')}`
}

const PAGE_SIZE = 10

export default function AdminUsers() {
    const navigate = useNavigate()
    const [users, setUsers] = useState<User[]>([])
    const [loading, setLoading] = useState(true)
    const [gradeFilter, setGradeFilter] = useState<number | null>(null)
    const [schoolFilter, setSchoolFilter] = useState<string>('')
    const [searchQuery, setSearchQuery] = useState('')
    const [selectedKeys, setSelectedKeys] = useState<Set<string>>(new Set())
    const [page, setPage] = useState(0)

    useEffect(() => {
        const fetchUsers = async () => {
            try {
                const data = await fetchUsersApi()
                setUsers(data)
            } catch {
                toast.error('ユーザーの取得に失敗しました')
            } finally {
                setLoading(false)
            }
        }
        fetchUsers()
    }, [])

    const schools = useMemo(() => {
        const set = new Set(users.map(u => u.school).filter(Boolean))
        return Array.from(set).sort()
    }, [users])

    const filteredUsers = useMemo(() => {
        return users.filter(u => {
            if (gradeFilter !== null && u.grade !== gradeFilter) return false
            if (schoolFilter && u.school !== schoolFilter) return false
            if (searchQuery) {
                const q = searchQuery.toLowerCase()
                return (
                    u.realName.toLowerCase().includes(q) ||
                    u.username.toLowerCase().includes(q) ||
                    (u.email && u.email.toLowerCase().includes(q))
                )
            }
            return true
        })
    }, [users, gradeFilter, schoolFilter, searchQuery])

    const totalPages = Math.max(1, Math.ceil(filteredUsers.length / PAGE_SIZE))
    const pagedUsers = filteredUsers.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE)

    const isAllSelected = pagedUsers.length > 0 && pagedUsers.every(u => selectedKeys.has(u.userKey))

    const toggleSelectAll = () => {
        if (isAllSelected) {
            setSelectedKeys(prev => {
                const next = new Set(prev)
                pagedUsers.forEach(u => next.delete(u.userKey))
                return next
            })
        } else {
            setSelectedKeys(prev => {
                const next = new Set(prev)
                pagedUsers.forEach(u => next.add(u.userKey))
                return next
            })
        }
    }

    const toggleSelect = (userKey: string) => {
        setSelectedKeys(prev => {
            const next = new Set(prev)
            if (next.has(userKey)) next.delete(userKey)
            else next.add(userKey)
            return next
        })
    }

    const handleDelete = async (userKey: string) => {
        if (!confirm('本当にこのユーザーを削除しますか？')) return
        try {
            await deleteUserApi(userKey)
            setUsers(prev => prev.filter(u => u.userKey !== userKey))
            setSelectedKeys(prev => {
                const next = new Set(prev)
                next.delete(userKey)
                return next
            })
            toast.success('ユーザーを削除しました')
        } catch {
            toast.error('削除に失敗しました')
        }
    }

    const handleBulkDelete = async () => {
        if (!confirm(`${selectedKeys.size}名のユーザーを削除しますか？`)) return
        try {
            await Promise.all(
                Array.from(selectedKeys).map(key => deleteUserApi(key))
            )
            setUsers(prev => prev.filter(u => !selectedKeys.has(u.userKey)))
            setSelectedKeys(new Set())
            toast.success('ユーザーを一括削除しました')
        } catch {
            toast.error('一括削除に失敗しました')
        }
    }

    useEffect(() => {
        setPage(0)
    }, [gradeFilter, schoolFilter, searchQuery])

    const paginationButtons = () => {
        const buttons: (number | '...')[] = []
        if (totalPages <= 5) {
            for (let i = 0; i < totalPages; i++) buttons.push(i)
        } else {
            buttons.push(0)
            if (page > 2) buttons.push('...')
            for (let i = Math.max(1, page - 1); i <= Math.min(totalPages - 2, page + 1); i++) {
                buttons.push(i)
            }
            if (page < totalPages - 3) buttons.push('...')
            buttons.push(totalPages - 1)
        }
        return buttons
    }

    return (
        <>
            {/* Header */}
            <div className="flex flex-col md:flex-row justify-between md:items-end gap-4 mb-8">
                <div>
                    <h2 className="text-3xl font-extrabold font-headline tracking-tight text-primary">受講生一覧</h2>
                </div>
                <button
                    onClick={() => navigate({ to: '/admin/user/add' })}
                    className="bg-gradient-to-br from-primary to-primary-container text-white px-6 py-3 rounded-lg font-bold flex items-center gap-2 shadow-lg shadow-primary/10 hover:shadow-primary/20 transition-all active:scale-95"
                >
                    <span className="material-symbols-outlined">person_add</span>
                    <span>受講生を追加</span>
                </button>
            </div>

            {/* Filter Bar */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
                <div className="bg-surface-container-low p-4 rounded-xl">
                    <label className="block text-[10px] font-bold text-slate-500 mb-2 uppercase tracking-wider font-label">
                        学年 (Grade)
                    </label>
                    <select
                        value={gradeFilter ?? ''}
                        onChange={e => setGradeFilter(e.target.value ? Number(e.target.value) : null)}
                        className="w-full bg-white border-none rounded-lg text-sm py-2 px-3 focus:ring-2 focus:ring-secondary/20 appearance-none shadow-sm"
                    >
                        <option value="">すべて</option>
                        {Object.entries(gradeLabels).map(([val, label]) => (
                            <option key={val} value={val}>{label}</option>
                        ))}
                    </select>
                </div>
                <div className="bg-surface-container-low p-4 rounded-xl">
                    <label className="block text-[10px] font-bold text-slate-500 mb-2 uppercase tracking-wider font-label">
                        校舎 (School)
                    </label>
                    <select
                        value={schoolFilter}
                        onChange={e => setSchoolFilter(e.target.value)}
                        className="w-full bg-white border-none rounded-lg text-sm py-2 px-3 focus:ring-2 focus:ring-secondary/20 appearance-none shadow-sm"
                    >
                        <option value="">すべて</option>
                        {schools.map(s => (
                            <option key={s} value={s}>{s}</option>
                        ))}
                    </select>
                </div>
                <div className="bg-surface-container-low p-4 rounded-xl">
                    <label className="block text-[10px] font-bold text-slate-500 mb-2 uppercase tracking-wider font-label">
                        検索 (Search)
                    </label>
                    <input
                        type="text"
                        placeholder="氏名・ユーザー名で検索..."
                        value={searchQuery}
                        onChange={e => setSearchQuery(e.target.value)}
                        className="w-full bg-white border-none rounded-lg text-sm py-2 px-3 focus:ring-2 focus:ring-secondary/20 shadow-sm placeholder:text-slate-400"
                    />
                </div>
                <div className="flex items-end">
                    <button
                        onClick={() => { setGradeFilter(null); setSchoolFilter(''); setSearchQuery('') }}
                        className="w-full bg-surface-container-high text-on-surface hover:bg-slate-200 transition-colors h-[50px] rounded-xl font-bold text-sm flex items-center justify-center gap-2"
                    >
                        <span className="material-symbols-outlined">filter_list_off</span>
                        <span>フィルターリセット</span>
                    </button>
                </div>
            </div>

            {/* Table Container */}
            <div className="bg-surface-container-lowest rounded-2xl overflow-hidden shadow-sm ring-1 ring-slate-200/50">
                {/* Bulk Actions Bar */}
                {selectedKeys.size > 0 && (
                    <div className="bg-primary px-6 py-3 flex items-center justify-between text-white">
                        <div className="flex items-center gap-2">
                            <span className="material-symbols-outlined text-lg">check_circle</span>
                            <span className="text-sm font-bold font-label">{selectedKeys.size} 名の学生を選択中</span>
                        </div>
                        <div className="flex items-center gap-3">
                            <button
                                onClick={handleBulkDelete}
                                className="text-xs bg-error-container text-on-error-container hover:bg-red-100 px-3 py-2 rounded-lg transition-colors flex items-center gap-1 font-bold"
                            >
                                <span className="material-symbols-outlined text-base">delete</span>
                                一括削除
                            </button>
                            <button
                                onClick={() => setSelectedKeys(new Set())}
                                className="text-xs text-white/60 hover:text-white px-2 py-2"
                            >
                                キャンセル
                            </button>
                        </div>
                    </div>
                )}

                {loading ? (
                    <div className="flex items-center justify-center py-20">
                        <span className="material-symbols-outlined text-4xl text-outline animate-pulse">hourglass_empty</span>
                    </div>
                ) : filteredUsers.length === 0 ? (
                    <div className="flex flex-col items-center justify-center py-20 text-center">
                        <span className="material-symbols-outlined text-5xl text-outline mb-4">person_off</span>
                        <p className="text-on-surface-variant font-body">該当するユーザーが見つかりません</p>
                    </div>
                ) : (
                    <>
                        <div className="overflow-x-auto">
                            <table className="w-full text-left border-collapse">
                                <thead className="bg-surface-container-low border-b border-slate-200/50">
                                    <tr>
                                        <th className="py-4 px-6 w-12 text-center">
                                            <input
                                                type="checkbox"
                                                checked={isAllSelected}
                                                onChange={toggleSelectAll}
                                                className="rounded border-slate-300 text-primary focus:ring-primary h-4 w-4"
                                            />
                                        </th>
                                        <th className="py-4 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-widest font-label">氏名 / ユーザー名</th>
                                        <th className="py-4 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-widest font-label">校舎</th>
                                        <th className="py-4 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-widest font-label">学年</th>
                                        <th className="py-4 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-widest font-label">メールアドレス</th>
                                        <th className="py-4 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-widest font-label">登録日</th>
                                        <th className="py-4 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-widest font-label">最終ログイン</th>
                                        <th className="py-4 px-6 text-right text-[10px] font-bold text-slate-500 uppercase tracking-widest font-label">操作</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-slate-100">
                                    {pagedUsers.map((user, idx) => {
                                        const selected = selectedKeys.has(user.userKey)
                                        return (
                                            <tr
                                                key={user.userKey}
                                                className={`hover:bg-slate-50/50 transition-colors group ${selected ? 'bg-blue-50/30' : ''}`}
                                            >
                                                <td className="py-4 px-6 text-center">
                                                    <input
                                                        type="checkbox"
                                                        checked={selected}
                                                        onChange={() => toggleSelect(user.userKey)}
                                                        className="rounded border-slate-300 text-primary focus:ring-primary h-4 w-4"
                                                    />
                                                </td>
                                                <td className="py-4 px-4">
                                                    <div className="flex items-center gap-3">
                                                        <div className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs ${avatarColors[idx % avatarColors.length]}`}>
                                                            {getInitials(user.realName)}
                                                        </div>
                                                        <div>
                                                            <div className="flex items-center gap-2">
                                                                <button
                                                                    onClick={() => navigate({ to: '/admin/user/edit', search: { userKey: user.userKey } })}
                                                                    className="text-sm font-bold text-on-surface hover:text-primary transition-colors"
                                                                >
                                                                    {user.realName}
                                                                </button>
                                                                {user.role === Role.admin && (
                                                                    <span className="px-1.5 py-0.5 bg-primary/10 text-primary rounded text-[9px] font-bold uppercase tracking-wider">
                                                                        管理者
                                                                    </span>
                                                                )}
                                                            </div>
                                                            <p className="text-xs text-slate-400 font-label">{user.username}</p>
                                                        </div>
                                                    </div>
                                                </td>
                                                <td className="py-4 px-4 text-sm text-slate-600">{user.school || '—'}</td>
                                                <td className="py-4 px-4">
                                                    <span className="px-2 py-1 bg-secondary-fixed text-on-secondary-container rounded-full text-[10px] font-bold">
                                                        {gradeLabels[user.grade] || `学年${user.grade}`}
                                                    </span>
                                                </td>
                                                <td className="py-4 px-4 text-sm font-label text-slate-500">{user.email || '—'}</td>
                                                <td className="py-4 px-4 text-sm text-slate-500">{formatDate(user.createdDate)}</td>
                                                <td className="py-4 px-4 text-sm text-slate-500">{formatDate(user.lastLoginDate)}</td>
                                                <td className="py-4 px-6 text-right">
                                                    <div className="flex justify-end gap-2">
                                                        <button
                                                            onClick={() => navigate({ to: '/admin/user/edit', search: { userKey: user.userKey } })}
                                                            className="p-2 text-slate-400 hover:text-primary hover:bg-primary/5 rounded-lg transition-colors"
                                                        >
                                                            <span className="material-symbols-outlined text-xl">edit</span>
                                                        </button>
                                                        <button
                                                            onClick={() => handleDelete(user.userKey)}
                                                            className="p-2 text-slate-400 hover:text-error hover:bg-error/5 rounded-lg transition-colors"
                                                        >
                                                            <span className="material-symbols-outlined text-xl">delete</span>
                                                        </button>
                                                    </div>
                                                </td>
                                            </tr>
                                        )
                                    })}
                                </tbody>
                            </table>
                        </div>

                        {/* Pagination Footer */}
                        <div className="bg-surface-container-low px-8 py-4 flex items-center justify-between border-t border-slate-200/50">
                            <p className="text-xs text-slate-500 font-label">
                                表示中: <span className="font-bold text-on-surface">{page * PAGE_SIZE + 1} - {Math.min((page + 1) * PAGE_SIZE, filteredUsers.length)}</span> / {filteredUsers.length} 件中
                            </p>
                            <div className="flex items-center gap-2">
                                <button
                                    onClick={() => setPage(0)}
                                    disabled={page === 0}
                                    className="p-2 rounded-lg hover:bg-white text-slate-400 transition-colors active:scale-95 disabled:opacity-30"
                                >
                                    <span className="material-symbols-outlined">first_page</span>
                                </button>
                                <button
                                    onClick={() => setPage(p => Math.max(0, p - 1))}
                                    disabled={page === 0}
                                    className="p-2 rounded-lg hover:bg-white text-slate-400 transition-colors active:scale-95 disabled:opacity-30"
                                >
                                    <span className="material-symbols-outlined">chevron_left</span>
                                </button>
                                <div className="flex items-center gap-1">
                                    {paginationButtons().map((btn, i) =>
                                        btn === '...' ? (
                                            <span key={`dots-${i}`} className="text-slate-400 px-1">...</span>
                                        ) : (
                                            <button
                                                key={btn}
                                                onClick={() => setPage(btn as number)}
                                                className={`w-8 h-8 rounded-lg font-bold text-xs transition-colors ${page === btn
                                                    ? 'bg-primary text-white'
                                                    : 'hover:bg-white text-on-surface'
                                                    }`}
                                            >
                                                {(btn as number) + 1}
                                            </button>
                                        )
                                    )}
                                </div>
                                <button
                                    onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))}
                                    disabled={page >= totalPages - 1}
                                    className="p-2 rounded-lg hover:bg-white text-slate-600 transition-colors active:scale-95 disabled:opacity-30"
                                >
                                    <span className="material-symbols-outlined">chevron_right</span>
                                </button>
                                <button
                                    onClick={() => setPage(totalPages - 1)}
                                    disabled={page >= totalPages - 1}
                                    className="p-2 rounded-lg hover:bg-white text-slate-600 transition-colors active:scale-95 disabled:opacity-30"
                                >
                                    <span className="material-symbols-outlined">last_page</span>
                                </button>
                            </div>
                        </div>
                    </>
                )}
            </div>
        </>
    )
}
