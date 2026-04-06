import React from "react";

type MaterialIconProps = {
    name: string;
    size?: "sm" | "md" | "lg" | "xl";
    fill?: boolean;
    className?: string;
};

const sizeMap = {
    sm: "text-sm",
    md: "text-base",
    lg: "text-2xl",
    xl: "text-4xl",
};

const MaterialIcon: React.FC<MaterialIconProps> = ({
    name,
    size = "md",
    fill = false,
    className = "",
}) => {
    const fillStyle = fill
        ? { fontVariationSettings: '"FILL" 1, "wght" 400, "GRAD" 0, "opsz" 24' }
        : undefined;

    return (
        <span
            className={`material-symbols-outlined ${sizeMap[size]} ${className}`}
            style={fillStyle}
        >
            {name}
        </span>
    );
};

export default MaterialIcon;
