import { useState } from "react";
import { login } from "../api/auth";
import { DecodedToken, LoginRequest } from "../types/api";
import { Role } from "../types/user";
import { useNavigate } from "@tanstack/react-router";
import { jwtDecode } from "jwt-decode";

export default function Login() {
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [keepLoggedIn, setKeepLoggedIn] = useState(false);
    const [errorMsg, setErrorMsg] = useState("");
    const navigate = useNavigate();

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        const payload: LoginRequest = { username, password, keepLoggedIn };
        try {
            const data = await login(payload);

            const decoded: DecodedToken = jwtDecode(data.accessToken);

            if (decoded.role === Role.admin) {
                navigate({ to: "/admin/dashboard" });
            } else {
                navigate({ to: "/student/dashboard" });
            }
            setErrorMsg(""); // 成功時にエラークリア
        } catch (err) {
            setErrorMsg("ログインに失敗しました。ユーザー名またはパスワードが正しくありません。");
        }
    };

    return (
        <div className=" absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 mx-auto min-h-screen bg-gradient-to-br from-blue-100 to-blue-300">
            <form
                onSubmit={handleSubmit}
                className="
                absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2
                m-auto bg-white shadow-xl rounded-2xl p-10 w-[400px] border border-gray-100"
            >
                <h2 className="text-3xl font-semibold text-center text-gray-800 mb-6">ログイン</h2>

                {errorMsg && (
                    <p className="text-red-500 text-sm mb-4 text-center">{errorMsg}</p>
                )}

                <div className="mb-5">
                    <label className="block text-sm text-gray-700 mb-1">ユーザネーム</label>
                    <input
                        type="text"
                        className="w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-400 shadow-sm"
                        required
                        value={username}
                        onChange={(e) => setUsername(e.target.value)}
                    />
                </div>

                <div className="mb-6">
                    <label className="block text-sm text-gray-700 mb-1">パスワード</label>
                    <input
                        type="password"
                        className="w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-400 shadow-sm"
                        required
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                    />
                </div>

                <div className="flex items-center mb-6">
                    <input
                        id="keepLoggedIn"
                        type="checkbox"
                        className="w-4 h-4 accent-blue-500 cursor-pointer"
                        checked={keepLoggedIn}
                        onChange={(e) => setKeepLoggedIn(e.target.checked)}
                    />
                    <label htmlFor="keepLoggedIn" className="ml-2 text-sm text-gray-600 cursor-pointer select-none">
                        ログイン状態を保持する
                    </label>
                </div>

                <button
                    type="submit"
                    className="w-full bg-blue-500 text-white font-medium py-2 rounded-lg hover:bg-blue-600 transition-colors duration-300"
                >
                    ログイン
                </button>
            </form>
        </div>

    );
}
