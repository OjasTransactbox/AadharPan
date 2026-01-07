import React, { useState } from 'react';
import InputField from '../InputField';

const Step1PersonalDetails = ({ formData, handleChange, onNext }) => {
    const [errors, setErrors] = useState({});

    // --- Validation Logic ---
    const validate = () => {
        let tempErrors = {};
        let isValid = true;

        // 1. Name Validation (Letters only, min 2 chars)
        const nameRegex = /^[A-Za-z\s]+$/;
        if (!formData.firstName.trim()) {
            tempErrors.firstName = "First name is required.";
            isValid = false;
        } else if (!nameRegex.test(formData.firstName) || formData.firstName.length < 2) {
            tempErrors.firstName = "Enter a valid first name (letters only).";
            isValid = false;
        }

        if (!formData.lastName.trim()) {
            tempErrors.lastName = "Last name is required.";
            isValid = false;
        } else if (!nameRegex.test(formData.lastName) || formData.lastName.length < 2) {
            tempErrors.lastName = "Enter a valid last name (letters only).";
            isValid = false;
        }

        // 2. Date of Birth (Must be 18+)
        if (!formData.dob) {
            tempErrors.dob = "Date of birth is required.";
            isValid = false;
        } else {
            const birthDate = new Date(formData.dob);
            const today = new Date();
            let age = today.getFullYear() - birthDate.getFullYear();
            const m = today.getMonth() - birthDate.getMonth();
            if (m < 0 || (m === 0 && today.getDate() < birthDate.getDate())) {
                age--;
            }
            if (age < 18) {
                tempErrors.dob = "You must be at least 18 years old.";
                isValid = false;
            }
        }

        // 3. Phone Number (10 digits)
        const phoneRegex = /^[0-9]{10}$/;
        // Remove spaces/dashes before checking
        const cleanPhone = formData.phone.replace(/[\s-]/g, '');
        if (!formData.phone) {
            tempErrors.phone = "Phone number is required.";
            isValid = false;
        } else if (!phoneRegex.test(cleanPhone)) {
            tempErrors.phone = "Please enter a valid 10-digit phone number.";
            isValid = false;
        }

        // 4. Address & City
        if (!formData.address1.trim() || formData.address1.length < 5) {
            tempErrors.address1 = "Please enter a valid street address.";
            isValid = false;
        }
        if (!formData.city.trim()) {
            tempErrors.city = "City is required.";
            isValid = false;
        }

        // 5. Zip Code (Numeric, 5-6 digits)
        const zipRegex = /^[0-9]{5,6}$/;
        if (!formData.zipCode) {
            tempErrors.zipCode = "Zip code is required.";
            isValid = false;
        } else if (!zipRegex.test(formData.zipCode)) {
            tempErrors.zipCode = "Enter a valid zip code (5-6 digits).";
            isValid = false;
        }

        setErrors(tempErrors);
        return isValid;
    };

    const handleSubmit = (e) => {
        e.preventDefault();
        // Run validation before proceeding
        if (validate()) {
            onNext();
        } else {
            // Scroll to top to show errors if needed
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }
    };

    return (
        <div className="fade-in">
            <div className="text-center mb-8">
                <h2 className="text-2xl font-bold text-gray-900">Personal Information</h2>
                <p className="text-sm text-gray-500 mt-1">Please enter your details exactly as they appear on your ID.</p>
            </div>

            <form onSubmit={handleSubmit} noValidate>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                    {/* First Name */}
                    <div>
                        <InputField
                            label="First Name"
                            placeholder="e.g. James"
                            value={formData.firstName}
                            onChange={(e) => {
                                handleChange('firstName', e.target.value);
                                if (errors.firstName) setErrors({ ...errors, firstName: null });
                            }}
                            error={errors.firstName} // Pass error prop to InputField if supported, or handle below
                        />
                        {errors.firstName && <p className="text-red-500 text-xs mt-1 ml-1">{errors.firstName}</p>}
                    </div>

                    {/* Last Name */}
                    <div>
                        <InputField
                            label="Last Name"
                            placeholder="e.g. Cameron"
                            value={formData.lastName}
                            onChange={(e) => {
                                handleChange('lastName', e.target.value);
                                if (errors.lastName) setErrors({ ...errors, lastName: null });
                            }}
                        />
                        {errors.lastName && <p className="text-red-500 text-xs mt-1 ml-1">{errors.lastName}</p>}
                    </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                    {/* Date of Birth */}
                    <div>
                        <InputField
                            label="Date of Birth"
                            type="date"
                            value={formData.dob}
                            onChange={(e) => {
                                handleChange('dob', e.target.value);
                                if (errors.dob) setErrors({ ...errors, dob: null });
                            }}
                        />
                        {errors.dob && <p className="text-red-500 text-xs mt-1 ml-1">{errors.dob}</p>}
                    </div>

                    {/* Phone Number */}
                    <div>
                        <InputField
                            label="Phone Number"
                            type="tel"
                            placeholder="1234567890"
                            value={formData.phone}
                            onChange={(e) => {
                                // Allow only numbers as input
                                const val = e.target.value.replace(/\D/g, '');
                                handleChange('phone', val);
                                if (errors.phone) setErrors({ ...errors, phone: null });
                            }}
                            maxLength={10}
                        />
                        {errors.phone && <p className="text-red-500 text-xs mt-1 ml-1">{errors.phone}</p>}
                    </div>
                </div>

                {/* Address Section */}
                <div className="mt-4">
                    <h3 className="text-sm font-semibold text-gray-900 mb-3 uppercase tracking-wider">Residential Address</h3>

                    <div className="mb-4">
                        <InputField
                            label="Street Address"
                            placeholder="123 Main St, Apt 4B"
                            value={formData.address1}
                            onChange={(e) => {
                                handleChange('address1', e.target.value);
                                if (errors.address1) setErrors({ ...errors, address1: null });
                            }}
                        />
                        {errors.address1 && <p className="text-red-500 text-xs mt-1 ml-1">{errors.address1}</p>}
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <InputField
                                label="City"
                                placeholder="New York"
                                value={formData.city}
                                onChange={(e) => {
                                    handleChange('city', e.target.value);
                                    if (errors.city) setErrors({ ...errors, city: null });
                                }}
                            />
                            {errors.city && <p className="text-red-500 text-xs mt-1 ml-1">{errors.city}</p>}
                        </div>

                        <div>
                            <InputField
                                label="Zip / Postal Code"
                                placeholder="10001"
                                value={formData.zipCode}
                                onChange={(e) => {
                                    const val = e.target.value.replace(/\D/g, '');
                                    handleChange('zipCode', val);
                                    if (errors.zipCode) setErrors({ ...errors, zipCode: null });
                                }}
                                maxLength={6}
                            />
                            {errors.zipCode && <p className="text-red-500 text-xs mt-1 ml-1">{errors.zipCode}</p>}
                        </div>
                    </div>
                </div>

                {/* Action Buttons */}
                <div className="mt-8 flex justify-end">
                    <button
                        type="submit"
                        className="bg-professional-blue hover:bg-professional-blue-hover text-white font-semibold py-3 px-8 rounded-xl transition-all duration-300 transform hover:-translate-y-0.5 shadow-lg flex items-center"
                    >
                        Save & Next
                        <svg className="w-5 h-5 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M14 5l7 7m0 0l-7 7m7-7H3" />
                        </svg>
                    </button>
                </div>
            </form>
        </div>
    );
};

export default Step1PersonalDetails;