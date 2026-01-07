import React from 'react';

const Stepper = ({ currentStep, steps }) => {
    return (
        <div className="w-full py-6">
            <div className="flex items-center justify-center">
                {steps.map((step, index) => {
                    const stepNumber = index + 1;
                    const isCompleted = currentStep > stepNumber;
                    const isActive = currentStep === stepNumber;

                    return (
                        <div key={index} className="flex items-center">
                            {/* Step Circle */}
                            <div className="relative flex flex-col items-center group">
                                <div
                                    className={`w-10 h-10 rounded-full flex items-center justify-center border-2 font-bold transition-all duration-300
                    ${isActive
                                            ? 'bg-professional-blue border-professional-blue text-white shadow-lg scale-110'
                                            : isCompleted
                                                ? 'bg-green-500 border-green-500 text-white'
                                                : 'bg-white border-gray-300 text-gray-400'
                                        }`}
                                >
                                    {isCompleted ? (
                                        <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" />
                                        </svg>
                                    ) : (
                                        stepNumber
                                    )}
                                </div>

                                {/* Step Label */}
                                <div className={`absolute top-12 w-32 text-center text-xs font-medium transition-colors duration-300 ${isActive ? 'text-professional-blue' : 'text-gray-500'}`}>
                                    {step}
                                </div>
                            </div>

                            {/* Connecting Line (Don't show after last step) */}
                            {index !== steps.length - 1 && (
                                <div className={`w-12 sm:w-24 h-1 mx-2 transition-all duration-500 ${isCompleted ? 'bg-green-500' : 'bg-gray-200'}`}></div>
                            )}
                        </div>
                    );
                })}
            </div>
        </div>
    );
};

export default Stepper;