import React from 'react';

const AuthLayout = ({ title, subtitle, children }) => {
    return (
        <div className="min-h-screen flex items-center justify-center px-4 py-8 bg-faint-grey">
            <div className="max-w-md w-full">
                <div className="bg-white rounded-2xl card-shadow p-8 fade-in relative overflow-hidden">
                    {/* Subtle top accent line */}
                    <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-professional-blue to-blue-400"></div>

                    <div className="text-center mb-8 slide-up" style={{ animationDelay: '0.1s' }}>
                        <h2 className="text-3xl font-bold text-gray-900">{title}</h2>
                        {subtitle && <p className="mt-2 text-sm text-gray-600">{subtitle}</p>}
                    </div>

                    <div className="slide-up" style={{ animationDelay: '0.2s' }}>
                        {children}
                    </div>
                </div>

                {/* Simple footer */}
                <div className="text-center mt-6 slide-up" style={{ animationDelay: '0.4s' }}>
                    <p className="text-sm text-gray-500">
                        Secure KYC Portal &copy; {new Date().getFullYear()}
                    </p>
                </div>
            </div>
        </div>
    );
};

export default AuthLayout;