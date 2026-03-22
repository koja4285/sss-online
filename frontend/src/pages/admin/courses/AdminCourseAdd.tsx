import { useNavigate } from '@tanstack/react-router'
import { useEffect, useMemo, useState } from 'react'
import { toast } from 'react-toastify'
import { apiClient } from '../../../api/apiClient'
import { CourseCreate } from '../../../types/courses'
import { User } from '../../../types/user'

interface UsersByGrade {
    [key: number]: User[];
}

const gradeLabels: { [key: number]: string } = {
    1: '中1',
    2: '中2',
    3: '中3',
    4: '高1',
    5: '高2',
    6: '高3',
    7: 'その他',
}

export default function AdminCourseAdd() {
    const navigate = useNavigate()
    const [users, setUsers] = useState<User[]>([])
    const [courseData, setCourseData] = useState<CourseCreate>({
        title: '',
        description: '',
        sortNo: 0,
        userKeys: []
    })
    const [loading, setLoading] = useState(false)
    const [expandedGrades, setExpandedGrades] = useState<number[]>([])

    const usersByGrade = useMemo(() => {
        return users.reduce((acc: UsersByGrade, user) => {
            if (!acc[user.grade]) {
                acc[user.grade] = [];
            }
            acc[user.grade].push(user);
            return acc;
        }, {});
    }, [users]);

    useEffect(() => {
        const fetchUsers = async () => {
            try {
                const response = await apiClient.get<User[]>('/admin/users')
                setUsers(response.data)
            } catch (error) {
                console.error('Failed to fetch users:', error)
                toast.error('ユーザー一覧の取得に失敗しました')
            }
        }
        fetchUsers()
    }, [])

    const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
        e.preventDefault()
        setLoading(true)
        try {
            await apiClient.post('/admin/courses', courseData)
            toast.success('講座を作成しました')
            navigate({ to: '/admin/courses' })
        } catch (error) {
            console.error('Failed to create course:', error)
            toast.error('講座の作成に失敗しました')
        } finally {
            setLoading(false)
        }
    }

    const handleUserSelection = (userKey: string) => {
        setCourseData(prev => {
            const currentUserKeys = prev.userKeys || []
            const newUserKeys = currentUserKeys.includes(userKey)
                ? currentUserKeys.filter(k => k !== userKey)
                : [...currentUserKeys, userKey]
            return { ...prev, userKeys: newUserKeys }
        })
    }

    const handleGradeSelection = (grade: number) => {
        const usersInGrade = usersByGrade[grade] || []
        const userKeysInGrade = usersInGrade.map(u => u.userKey)

        setCourseData(prev => {
            const currentUserKeys = prev.userKeys || []
            const allSelected = userKeysInGrade.every(k => currentUserKeys.includes(k))

            const newUserKeys = allSelected
                ? currentUserKeys.filter(k => !userKeysInGrade.includes(k))
                : [...new Set([...currentUserKeys, ...userKeysInGrade])]

            return { ...prev, userKeys: newUserKeys }
        })
    }

    const toggleGrade = (grade: number) => {
        setExpandedGrades(prev =>
            prev.includes(grade)
                ? prev.filter(g => g !== grade)
                : [...prev, grade]
        )
    }

    const isGradeSelected = (grade: number) => {
        const usersInGrade = usersByGrade[grade] || []
        return usersInGrade.every(user => courseData.userKeys?.includes(user.userKey))
    }

    const isGradePartiallySelected = (grade: number) => {
        const usersInGrade = usersByGrade[grade] || []
        const selectedCount = usersInGrade.filter(user => courseData.userKeys?.includes(user.userKey)).length
        return selectedCount > 0 && selectedCount < usersInGrade.length
    }

    return (
        <div className="container mx-auto px-4 py-8">
            <h1 className="text-2xl font-bold mb-6">講座を追加</h1>
            <div className="bg-white shadow-md rounded-lg p-6">
                <form onSubmit={handleSubmit} className="space-y-6">
                    <div>
                        <label htmlFor="title" className="block text-sm font-medium text-gray-700">
                            講座名 <span className="text-red-500">*</span>
                        </label>
                        <input
                            type="text"
                            id="title"
                            required
                            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                            value={courseData.title}
                            onChange={(e) => setCourseData({ ...courseData, title: e.target.value })}
                        />
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                            <label htmlFor="description" className="block text-sm font-medium text-gray-700">
                                説明
                            </label>
                            <textarea
                                id="description"
                                rows={4}
                                className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                                value={courseData.description}
                                onChange={(e) => setCourseData({ ...courseData, description: e.target.value })}
                            />
                        </div>

                        <div>
                            <label htmlFor="sortNo" className="block text-sm font-medium text-gray-700">
                                表示順
                            </label>
                            <input
                                type="number"
                                id="sortNo"
                                className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                                value={courseData.sortNo}
                                onChange={(e) => setCourseData({ ...courseData, sortNo: parseInt(e.target.value) || 0 })}
                            />
                        </div>
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                            受講可能なユーザー
                        </label>
                        <div className="border rounded-md divide-y">
                            {Object.entries(usersByGrade)
                                .sort(([a], [b]) => Number(a) - Number(b))
                                .map(([grade, gradeUsers]) => (
                                    <div key={grade} className="p-2">
                                        <div className="flex items-center space-x-2">
                                            <input
                                                type="checkbox"
                                                checked={isGradeSelected(Number(grade))}
                                                ref={input => {
                                                    if (input) {
                                                        input.indeterminate = isGradePartiallySelected(Number(grade));
                                                    }
                                                }}
                                                onChange={() => handleGradeSelection(Number(grade))}
                                                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                            />
                                            <button
                                                type="button"
                                                onClick={() => toggleGrade(Number(grade))}
                                                className="flex items-center space-x-2 text-sm font-medium text-gray-700 hover:text-gray-900"
                                            >
                                                <span>{gradeLabels[Number(grade)]}</span>
                                                <span className="text-gray-500">({gradeUsers.length}名)</span>
                                                <svg
                                                    className={`w-4 h-4 transform transition-transform ${expandedGrades.includes(Number(grade)) ? 'rotate-90' : ''
                                                        }`}
                                                    fill="none"
                                                    stroke="currentColor"
                                                    viewBox="0 0 24 24"
                                                >
                                                    <path
                                                        strokeLinecap="round"
                                                        strokeLinejoin="round"
                                                        strokeWidth={2}
                                                        d="M9 5l7 7-7 7"
                                                    />
                                                </svg>
                                            </button>
                                        </div>
                                        {expandedGrades.includes(Number(grade)) && (
                                            <div className="ml-6 mt-2 grid grid-cols-2 md:grid-cols-3 gap-2">
                                                {gradeUsers.map((user: User) => (
                                                    <label key={user.userKey} className="flex items-center space-x-2">
                                                        <input
                                                            type="checkbox"
                                                            checked={courseData.userKeys?.includes(user.userKey)}
                                                            onChange={() => handleUserSelection(user.userKey)}
                                                            className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                                        />
                                                        <span className="text-sm">{user.realName} - {user.school}</span>
                                                    </label>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                ))}
                        </div>
                    </div>

                    <div className="flex justify-end space-x-4">
                        <button
                            type="button"
                            onClick={() => navigate({ to: '/admin/courses' })}
                            className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50"
                        >
                            キャンセル
                        </button>
                        <button
                            type="submit"
                            disabled={loading}
                            className="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-500 hover:bg-blue-600 disabled:opacity-50"
                        >
                            {loading ? '保存中...' : '保存'}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    )
}