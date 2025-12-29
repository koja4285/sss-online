import { Link, useNavigate } from '@tanstack/react-router'
import { createColumnHelper, flexRender, getCoreRowModel, useReactTable } from '@tanstack/react-table'
import { useEffect, useState } from 'react'
import { apiClient } from '../../../api/apiClient'
import { Course } from '../../../types/courses'

const columnHelper = createColumnHelper<Course>()

const columns = [
    columnHelper.accessor('title', {
        header: '講座名',
        cell: info => (
            <Link
                to="/admin/lectures"
                search={{ courseId: info.row.original.id.toString() }}
                className="text-blue-600 hover:text-blue-800 hover:underline"
            >
                {info.getValue()}
            </Link>
        ),
    }),
    columnHelper.accessor('userCount', {
        header: '受講者数',
        cell: info => info.getValue(),
    }),
    columnHelper.accessor('lectureCount', {
        header: '講義数',
        cell: info => info.getValue(),
    }),
]

export default function AdminCourses() {
    const [courses, setCourses] = useState<Course[]>([])
    const navigate = useNavigate()

    useEffect(() => {
        const fetchCourses = async () => {
            try {
                const response = await apiClient.get<Course[]>('/admin/courses')
                setCourses(response.data)
            } catch (error) {
                console.error('Failed to fetch courses:', error)
                // Handle error appropriately
            }
        }
        fetchCourses()
    }, [])

    const table = useReactTable({
        data: courses,
        columns,
        getCoreRowModel: getCoreRowModel(),
    })

    return (
        <div className="container mx-auto px-4 py-8">
            <div className="flex justify-between items-center mb-6">
                <h1 className="text-2xl font-bold">講座一覧</h1>
                <button
                    onClick={() => navigate({ to: '/admin/courses/add' })}
                    className="bg-blue-500 hover:bg-blue-600 text-white font-semibold py-2 px-4 rounded"
                >
                    講座を追加
                </button>
            </div>

            <div className="bg-white shadow-md rounded-lg overflow-hidden">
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
            </div>
        </div>
    )
}