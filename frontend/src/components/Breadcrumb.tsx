import { Link } from '@tanstack/react-router';
import React from 'react';

export type BreadcrumbProps = {
    items: [label: string, path: string][];
};

const Breadcrumb: React.FC<BreadcrumbProps> = ({ items }) => {
    return (
        <nav className="text-sm text-gray-600 my-4" aria-label="Breadcrumb">
            <ol className="list-none p-0 inline-flex items-center">
                {items.map(([label, path], index) => {
                    const isLast = index === items.length - 1;
                    return (
                        <li key={path} className="flex items-center">
                            {!isLast ? (
                                <>
                                    <Link to={path} className="text-blue-600 hover:underline">
                                        {label}
                                    </Link>
                                    <span className="mx-2">/</span>
                                </>
                            ) : (
                                <span className="text-gray-500">{label}</span>
                            )}
                        </li>
                    );
                })}
            </ol>
        </nav>
    );
};

export default Breadcrumb;
