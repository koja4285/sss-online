import { Link, useNavigate, useSearch } from '@tanstack/react-router'
import { createColumnHelper, flexRender, getCoreRowModel, useReactTable } from '@tanstack/react-table'
import { useEffect, useState } from 'react'
import { apiClient } from '../../../api/apiClient'
import { Course } from '../../../types/courses'
import { Lecture, LectureKind } from '../../../types/lectures'

const columnHelper = createColumnHelper<Lecture>()

const columns = [
    columnHelper.accessor('title', {
        header: '講義名',
        cell: info => (
            <div
                className="flex items-center space-x-4">
                <Link
                    to="/admin/lecture/preview"
                    search={{ lectureKey: info.row.original.lectureKey }}
                    className="text-blue-600 hover:text-blue-800 hover:underline"
                >
                    {info.getValue()}
                </Link>
            </div>
        ),
    }),
    columnHelper.accessor('kind', {
        header: '種類',
        cell: info => {
            const kind = info.getValue()
            switch (kind) {
                case LectureKind.Video:
                    return '動画'
                case LectureKind.Document:
                    return '資料'
                case LectureKind.Quiz:
                    return 'クイズ'
                default:
                    return '-'
            }
        },
    }),
    columnHelper.accessor('sortNo', {
        header: '表示順',
        cell: info => info.getValue(),
    }),
]

export default function AdminLectures() {
    const { courseKey } = useSearch({ from: '/admin/lectures' })
    const navigate = useNavigate()
    const [lectures, setLectures] = useState<Lecture[]>([])
    const [course, setCourse] = useState<Course | null>(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        const fetchData = async () => {
            try {
                const [courseResponse, lecturesResponse] = await Promise.all([
                    apiClient.get<Course>(`/admin/courses/${courseKey}`),
                    apiClient.get<Lecture[]>(`/admin/lectures`, {
                        params: { courseKey }
                    })
                ])
                setCourse(courseResponse.data)
                setLectures(lecturesResponse.data)
            } catch (error) {
                console.error('Failed to fetch lectures:', error)
                setError('講義一覧の取得に失敗しました')
            } finally {
                setLoading(false)
            }
        }

        fetchData()
    }, [courseKey])

    const table = useReactTable({
        data: lectures,
        columns,
        getCoreRowModel: getCoreRowModel(),
    })

    if (loading) {
        return <div className="p-4">読み込み中...</div>
    }

    if (error) {
        return <div className="p-4 text-red-500">{error}</div>
    }

    return (
        <div className="container mx-auto px-4 py-8">
            <div className="flex justify-between items-center mb-6">
                <div>
                    <h1 className="text-2xl font-bold mb-2">{course?.title}</h1>
                    <p className="text-gray-600">{course?.description}</p>
                </div>
                <div
                    className="flex space-x-4">
                    <button
                        onClick={() => navigate({
                            to: '/admin/course/edit',
                            search: { courseKey }
                        })}
                        className="px-4 py-2 text-gray-700 border border-gray-300 rounded hover:bg-gray-50"
                    >
                        講座編集
                    </button>
                    <button
                        onClick={() => navigate({
                            to: '/admin/lecture/add',
                            search: { courseKey }
                        })}
                        className="bg-blue-500 hover:bg-blue-600 text-white px-4 py-2 rounded"
                    >
                        講義を追加
                    </button>
                </div>
            </div>

            <div className="bg-white shadow-md rounded-lg overflow-hidden">
                {lectures.length === 0 ? (
                    <div className="p-8 text-center text-gray-500">
                        講義がありません。上の「講義を追加」ボタンから追加してください。
                    </div>
                ) : (
                    <table className="min-w-full divide-y divide-gray-200">
                        <thead className="bg-gray-50">
                            {table.getHeaderGroups().map(headerGroup => (
                                <tr key={headerGroup.id}>
                                    {headerGroup.headers.map(header => (
                                        <th
                                            key={header.id}
                                            className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider"
                                        >
                                            {flexRender(
                                                header.column.columnDef.header,
                                                header.getContext()
                                            )}
                                        </th>
                                    ))}
                                </tr>
                            ))}
                        </thead>
                        <tbody className="bg-white divide-y divide-gray-200">
                            {table.getRowModel().rows.map(row => (
                                <tr key={row.id} className="hover:bg-gray-50">
                                    {row.getVisibleCells().map(cell => (
                                        <td
                                            key={cell.id}
                                            className="px-6 py-4 whitespace-nowrap text-sm text-gray-900"
                                        >
                                            {flexRender(
                                                cell.column.columnDef.cell,
                                                cell.getContext()
                                            )}
                                        </td>
                                    ))}
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </div>
        </div>
    )
}
