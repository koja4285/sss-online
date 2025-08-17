import React, { useState } from "react";
import { Menu, X } from "lucide-react";
import { useNavigate } from "@tanstack/react-router";

type BaseHeaderProps = {
    links: { label: string; to: string; onClick?: () => void }[];
};

const BaseHeader: React.FC<BaseHeaderProps> = ({ links }) => {
    const [menuOpen, setMenuOpen] = useState(false);
    const navigate = useNavigate();

    const handleLogout = () => {
        localStorage.removeItem("accessToken");
        navigate("/login");
    };

    const allLinks = [...links, { label: "ログアウト", to: "#", onClick: handleLogout }];

    return (
        <header className="bg-white shadow-md px-4 py-3 relative z-50">
            <div className="flex justify-between items-center">
                {/* ロゴ + 会社名 */}
                <div className="flex items-center space-x-2">
                    <div className="w-8 h-8 bg-gray-300 rounded-full" />
                    <span className="text-xl font-bold">会社名</span>
                </div>

                {/* ハンバーガー（モバイル） */}
                <div className="md:hidden">
                    <button onClick={() => setMenuOpen(!menuOpen)}>
                        {menuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
                    </button>
                </div>

                {/* PCメニュー */}
                <nav className="hidden md:flex space-x-6 items-center">
                    {allLinks.map(({ label, to, onClick }) => (
                        <a
                            key={label}
                            href={to}
                            onClick={onClick}
                            className="text-gray-700 hover:text-blue-600"
                        >
                            {label}
                        </a>
                    ))}
                </nav>
            </div>

            {/* モバイルドロワー */}
            {menuOpen && (
                <div className="absolute top-full right-4 mt-2 w-48 bg-white border shadow-md rounded-md p-3 md:hidden z-50">
                    {allLinks.map(({ label, to, onClick }) => (
                        <a
                            key={label}
                            href={to}
                            onClick={() => {
                                setMenuOpen(false);
                                onClick?.();
                            }}
                            className="block text-gray-700 hover:text-blue-600 mb-2"
                        >
                            {label}
                        </a>
                    ))}
                </div>
            )}
        </header>
    );
};

export default BaseHeader;
