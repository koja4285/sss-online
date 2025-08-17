import { useState } from "react"
import { useNavigate } from "@tanstack/react-router"
import { apiClient } from "../../api/client"
import { endpoints } from "../../api/endpoints"
import Breadcrumb, { BreadcrumbProps } from "../../components/Breadcrumb"

type UserForm = {
    Username: string
    Password: string
    RealName: string
    Role?: number
    School?: string
    Grade: number
    Email?: string
    Birthday?: string
}

export default function AdminUserAdd() {
    const navigate = useNavigate()
    const [form, setForm] = useState<UserForm>({
        Username: "",
        Password: "",
        RealName: "",
        Role: 1,
        School: "",
        Grade: 1,
        Email: "",
        Birthday: "",
    })

    const [loading, setLoading] = useState(false)
    const [error, setError] = useState<string | null>(null)

    const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
        const { name, value } = e.target
        setForm(prev => ({
            ...prev,
            [name]: name === "Grade" || name === "Role" ? Number(value) : value,
        }))
    }

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault()
        setLoading(true)
        setError(null)
        try {
            await apiClient.post(endpoints.adminUserAdd, form)
            navigate({ to: "/admin/users" })
        } catch (err: any) {
            setError(err.response?.data?.detail || "登録に失敗しました")
        } finally {
            setLoading(false)
        }
    }

    return (
        <div className="flex items-center justify-center min-h-screen bg-gray-100 w-screen">
            <div className="w-full max-w-md p-8 bg-white rounded shadow">
                <h2 className="text-2xl font-semibold mb-6 text-center">ユーザー登録</h2>

                {error && <p className="text-red-600 mb-4 text-sm">{error}</p>}

                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className="block mb-1 font-medium">
                            ユーザー名（ログイン時に必要） <span className="text-red-500">*</span>
                        </label>
                        <input
                            name="Username"
                            value={form.Username}
                            onChange={handleChange}
                            required
                            className="w-full border px-3 py-2 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                    </div>

                    <div>
                        <label className="block mb-1 font-medium">
                            氏名 <span className="text-red-500">*</span>
                        </label>
                        <input
                            name="RealName"
                            value={form.RealName}
                            onChange={handleChange}
                            required
                            className="w-full border px-3 py-2 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                    </div>

                    <div>
                        <label className="block mb-1 font-medium">
                            学校名 <span className="text-red-500">*</span>
                        </label>
                        <input
                            name="School"
                            value={form.School}
                            onChange={handleChange}
                            required
                            className="w-full border px-3 py-2 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                    </div>

                    <div>
                        <label className="block mb-1 font-medium">
                            役割 <span className="text-red-500">*</span>
                        </label>
                        <select
                            name="Role"
                            value={form.Role}
                            onChange={handleChange}
                            required
                            defaultValue={2}
                            className="w-full border px-3 py-2 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
                        >
                            <option value={1}>管理者</option>
                            <option value={2}>学生</option>
                        </select>
                    </div>

                    <div>
                        <label className="block mb-1 font-medium">
                            学年 <span className="text-red-500">*</span>
                        </label>
                        <select
                            name="Grade"
                            value={form.Grade}
                            onChange={handleChange}
                            required
                            className="w-full border px-3 py-2 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
                        >
                            <option value={1}>中1</option>
                            <option value={2}>中2</option>
                            <option value={3}>中3</option>
                            <option value={4}>高1</option>
                            <option value={5}>高2</option>
                            <option value={6}>高3</option>
                            <option value={7}>その他</option>
                        </select>
                    </div>

                    <div>
                        <label className="block mb-1 font-medium">メールアドレス</label>
                        <input
                            name="Email"
                            type="email"
                            value={form.Email}
                            onChange={handleChange}
                            className="w-full border px-3 py-2 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                    </div>

                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700 transition"
                    >
                        {loading ? "登録中..." : "登録"}
                    </button>
                </form>
            </div>
        </div>
    )
}
