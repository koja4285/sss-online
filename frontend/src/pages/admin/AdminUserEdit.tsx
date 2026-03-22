import { useNavigate, useSearch, } from "@tanstack/react-router";
import React, { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "react-toastify";
import { apiClient } from "../../api/apiClient";
import { User } from "../../types/user";

const AdminUserEdit: React.FC = () => {
    const { userKey } = useSearch({ from: "/admin/user/edit" });
    const navigate = useNavigate();
    const { register, handleSubmit, reset } = useForm<User>();
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        if (!userKey) {
            setError("ユーザーキーが指定されていません。");
            setLoading(false);
            return;
        }

        const fetchUser = async () => {
            try {
                const response = await apiClient.get(`/admin/users/${userKey}`);
                reset(response.data);
            } catch (err: any) {
                setError("ユーザー情報の取得に失敗しました。");
            } finally {
                setLoading(false);
            }
        };

        fetchUser();
    }, [userKey, reset]);

    const onSubmit = async (formData: User) => {
        try {
            await apiClient.put(`/admin/users/${userKey}`, formData);
            toast.success("ユーザー情報を更新しました！");
            navigate({ to: "/admin/users" });
        } catch (err: any) {
            setError("ユーザー情報の更新に失敗しました。");
        }
    };

    const handleDelete = async () => {
        if (!confirm("本当にこのユーザーを削除しますか？")) return;

        try {
            await apiClient.delete(`/admin/users/${userKey}`);
            toast.success("ユーザーを削除しました！");
            navigate({ to: "/admin/users" });
        } catch (err) {
            toast.error("ユーザーの削除に失敗しました。");
        }
    };

    if (loading) return <p>読み込み中...</p>;

    return (
        <div className="max-w-md mx-auto mt-8">
            <h2 className="text-2xl font-bold mb-4">ユーザー編集</h2>
            {error && <p className="text-red-500 mb-4">{error}</p>}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
                <div>
                    <label className="block mb-1">ユーザー名</label>
                    <input {...register("username", { required: true })} className="w-full border px-3 py-2" />
                </div>
                <div>
                    <label className="block mb-1">氏名</label>
                    <input {...register("realName", { required: true })} className="w-full border px-3 py-2" />
                </div>
                <div>
                    <label className="block mb-1">ロール</label>
                    <select {...register("role", { required: true })} className="w-full border px-3 py-2">
                        <option value={1}>管理者</option>
                        <option value={2}>生徒</option>
                    </select>
                </div>
                <div>
                    <label className="block mb-1">学校</label>
                    <input {...register("school")} className="w-full border px-3 py-2" />
                </div>
                <div>
                    <label className="block mb-1">学年</label>
                    <input type="number" {...register("grade", { required: true })} className="w-full border px-3 py-2" />
                </div>
                <div>
                    <label className="block mb-1">メール</label>
                    <input type="email" {...register("email")} className="w-full border px-3 py-2" />
                </div>
                <div>
                    <label className="block mb-1">誕生日</label>
                    <input type="date" {...register("birthday")} className="w-full border px-3 py-2" />
                </div>
                <div className="flex justify-between mt-6">
                    <button
                        type="submit"
                        className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
                    >
                        更新
                    </button>

                    <button
                        type="button"
                        onClick={handleDelete}
                        className="bg-red-600 text-white px-4 py-2 rounded hover:bg-red-700"
                    >
                        削除
                    </button>
                </div>
            </form>
        </div>
    );
};

export default AdminUserEdit;
