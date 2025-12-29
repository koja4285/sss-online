// src/pages/admin/AdminUsers.tsx
import { useNavigate } from '@tanstack/react-router';
import {
    ColumnDef,
    flexRender,
    getCoreRowModel,
    getFilteredRowModel,
    getPaginationRowModel,
    getSortedRowModel,
    SortingState,
    useReactTable,
} from '@tanstack/react-table';
import React, { useEffect, useMemo, useState } from 'react';
import { apiClient } from '../../api/apiClient';
import { User } from '../../types/user';

const AdminUsers: React.FC = () => {
    const navigate = useNavigate();
    const [users, setUsers] = useState<User[]>([]);
    const [globalFilter, setGlobalFilter] = useState<string>('');
    const [sorting, setSorting] = useState<SortingState>([]);
    const [pagination, setPagination] = useState<{ pageIndex: number; pageSize: number }>({
        pageIndex: 0,
        pageSize: 10,
    });

    useEffect(() => {
        const fetchUsers = async () => {
            try {
                const response = await apiClient.get('/admin/users');
                console.log(response.data);
                setUsers(response.data);
            } catch (error) {
                console.error('ユーザーの取得に失敗しました:', error);
            }
        };

        fetchUsers();
    }, []);

    const columns = useMemo<ColumnDef<User>[]>(
        () => [
            {
                accessorKey: 'realName',
                header: '氏名',
                cell: ({ row }) => (
                    <button
                        onClick={() => navigate({ to: '/admin/user/edit', search: { userId: row.original.id as unknown as string } })}
                        className="text-blue-600 hover:underline"
                    >
                        {row.original.realName}
                    </button>
                ),
            },
            {
                accessorKey: 'school',
                header: '学校',
            },
            {
                accessorKey: 'grade',
                header: '学年',
            },
        ],
        [navigate]
    );

    const table = useReactTable({
        data: users,
        columns,
        state: {
            globalFilter,
            sorting,
            pagination,
        },
        onGlobalFilterChange: setGlobalFilter,
        onSortingChange: setSorting,
        onPaginationChange: setPagination,
        getCoreRowModel: getCoreRowModel(),
        getSortedRowModel: getSortedRowModel(),
        getFilteredRowModel: getFilteredRowModel(),
        getPaginationRowModel: getPaginationRowModel(),
    });

    return (
        <div className="p-4">
            <h1 className="text-2xl font-bold mb-4">生徒一覧</h1>

            {/* フィルター入力 */}
            <input
                type="text"
                placeholder="検索..."
                value={globalFilter ?? ''}
                onChange={(e) => setGlobalFilter(e.target.value)}
                className="mb-4 p-2 border rounded w-full md:w-1/3"
            />

            {/* テーブル */}
            <div className="overflow-x-auto">
                <table className="min-w-full border border-gray-200">
                    <thead className="bg-gray-100">
                        {table.getHeaderGroups().map((headerGroup) => (
                            <tr key={headerGroup.id}>
                                {headerGroup.headers.map((header) => (
                                    <th
                                        key={header.id}
                                        onClick={header.column.getToggleSortingHandler()}
                                        className="p-2 cursor-pointer text-left"
                                    >
                                        {flexRender(header.column.columnDef.header, header.getContext())}
                                        {{
                                            asc: ' 🔼',
                                            desc: ' 🔽',
                                        }[header.column.getIsSorted() as string] ?? null}
                                    </th>
                                ))}
                            </tr>
                        ))}
                    </thead>
                    <tbody>
                        {table.getRowModel().rows.map((row) => (
                            <tr key={row.id} className="border-t">
                                {row.getVisibleCells().map((cell) => (
                                    <td key={cell.id} className="p-2">
                                        {flexRender(cell.column.columnDef.cell, cell.getContext())}
                                    </td>
                                ))}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            {/* ページネーション */}
            <div className="flex items-center justify-between mt-4">
                <div>
                    <button
                        onClick={() => table.previousPage()}
                        disabled={!table.getCanPreviousPage()}
                        className="px-3 py-1 border rounded mr-2 disabled:opacity-50"
                    >
                        前へ
                    </button>
                    <button
                        onClick={() => table.nextPage()}
                        disabled={!table.getCanNextPage()}
                        className="px-3 py-1 border rounded disabled:opacity-50"
                    >
                        次へ
                    </button>
                </div>
                <span>
                    ページ{' '}
                    <strong>
                        {table.getState().pagination.pageIndex + 1} / {table.getPageCount()}
                    </strong>
                </span>
            </div>
        </div>
    );
};

export default AdminUsers;
