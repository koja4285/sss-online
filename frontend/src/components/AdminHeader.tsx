import BaseHeader from "./BaseHeader";

const AdminHeader = () => {
    const links = [
        { label: "生徒一覧", to: "/admin/users" },
        { label: "コース一覧", to: "/admin/courses" },
    ];

    return <BaseHeader links={links} />;
};

export default AdminHeader;
