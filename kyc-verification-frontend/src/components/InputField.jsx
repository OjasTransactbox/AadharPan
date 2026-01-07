import React from 'react';

const InputField = ({ label, type = 'text', placeholder, value, onChange, required = false, icon }) => {
    return (
        <div className="mb-5">
            <label className="block text-sm font-medium text-gray-700 mb-2">
                {label} {required && <span className="text-red-500">*</span>}
            </label>
            <div className="relative rounded-md shadow-sm">
                {icon && (
                    <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-gray-400">
                        {icon}
                    </div>
                )}
                <input
                    type={type}
                    className={`block w-full ${icon ? 'pl-10' : 'pl-4'} pr-4 py-3 text-gray-900 border-gray-300 rounded-xl focus:ring-professional-blue focus:border-professional-blue sm:text-sm border transition-colors duration-200 ease-in-out outline-none bg-gray-50 focus:bg-white`}
                    placeholder={placeholder}
                    value={value}
                    onChange={onChange}
                    required={required}
                />
            </div>
        </div>
    );
};

export default InputField;