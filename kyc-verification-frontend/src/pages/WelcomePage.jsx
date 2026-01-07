import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';

const WelcomePage = () => {
    const navigate = useNavigate();
    const [isLoading, setIsLoading] = useState(false);

    const handleProceed = () => {
        setIsLoading(true);
        // Simulate processing time
        setTimeout(() => {
            setIsLoading(false);
            navigate('/verification'); // UPDATED PATH
        }, 1500);
    };

    return (
        <div className="min-h-screen flex items-center justify-center px-4 py-8 bg-faint-grey">
            <div className="max-w-md w-full">
                <div className="bg-white rounded-2xl card-shadow p-8 fade-in">

                    {/* Icon */}
                    <div className="flex justify-center mb-8">
                        <div className="w-16 h-16 rounded-full flex items-center justify-center slide-up bg-gradient-to-br from-professional-blue to-blue-500">
                            <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.031 9-11.622 0-1.042-.133-2.052-.382-3.016z"></path>
                            </svg>
                        </div>
                    </div>

                    {/* Title */}
                    <div className="text-center mb-6 slide-up" style={{ animationDelay: '0.1s' }}>
                        <h1 className="text-2xl font-bold text-gray-900 mb-2">Welcome to KYC Verification</h1>
                        <div className="w-16 h-0.5 bg-professional-blue mx-auto"></div>
                    </div>

                    {/* Message */}
                    <div className="text-center mb-8 slide-up" style={{ animationDelay: '0.2s' }}>
                        <p className="text-gray-600 leading-relaxed mb-4">
                            We're committed to maintaining the highest security standards to protect your identity.
                        </p>
                        <p className="text-gray-600 leading-relaxed">
                            Please complete the verification process to unlock all features.
                        </p>
                    </div>

                    {/* Features */}
                    <div className="mb-8 slide-up" style={{ animationDelay: '0.3s' }}>
                        <div className="space-y-3">
                            {[
                                "Quick and secure verification process",
                                "Bank-level encryption for data protection",
                                "Complete process in under 5 minutes"
                            ].map((feature, index) => (
                                <div key={index} className="flex items-center text-sm text-gray-700">
                                    <div className="w-2 h-2 bg-professional-blue rounded-full mr-3 flex-shrink-0"></div>
                                    <span>{feature}</span>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Button */}
                    <div className="slide-up" style={{ animationDelay: '0.4s' }}>
                        <button
                            onClick={handleProceed}
                            disabled={isLoading}
                            className="w-full bg-professional-blue hover:bg-professional-blue-hover text-white font-semibold py-4 px-6 rounded-xl transition-all duration-300 transform hover:-translate-y-0.5 focus:outline-none focus:ring-4 focus:ring-blue-200 focus:ring-opacity-50 shadow-lg disabled:opacity-70"
                        >
                            {isLoading ? (
                                <div className="flex items-center justify-center">
                                    <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                                    </svg>
                                    Processing...
                                </div>
                            ) : "Proceed to Begin"}
                        </button>
                    </div>

                    {/* Footer */}
                    <div className="mt-6 text-center slide-up" style={{ animationDelay: '0.5s' }}>
                        <p className="text-xs text-gray-500">
                            Your information is protected by 256-bit SSL encryption
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default WelcomePage;