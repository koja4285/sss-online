import BaseHeader from "./BaseHeader";

const StudentHeader = () => {
    const links = [
        { label: "コース一覧", to: "/student/courses" },
        { label: "個人設定", to: "/student/edit" },
    ];

    return <BaseHeader links={links} />;
};

export default StudentHeader;
