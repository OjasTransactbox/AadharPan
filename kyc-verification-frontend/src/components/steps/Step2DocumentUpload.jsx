import React, { useState } from 'react';

const FileUploadBox = ({ label, file, onUpload, onRemove, required = false, optional = false, errorMessage }) => {
    return (
        <div className="mb-5">
            <div className="flex justify-between items-end mb-2">
                <label className="block text-sm font-medium text-gray-700">
                    {label}
                    {required && <span className="text-red-500 ml-1">*</span>}
                    {optional && <span className="text-gray-400 ml-1 text-xs">(Optional)</span>}
                </label>
                {file && <span className="text-xs text-green-600 font-medium flex items-center">
                    <svg className="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" /></svg>
                    Uploaded
                </span>}
            </div>

            {!file ? (
                <div className={`relative border-2 border-dashed rounded-xl transition-all duration-300 group cursor-pointer p-6 flex flex-col items-center justify-center text-center ${errorMessage ? 'border-red-300 bg-red-50' : 'border-gray-300 bg-gray-50 hover:bg-blue-50 hover:border-professional-blue'}`}>
                    <input
                        type="file"
                        // z-50 ensures input is clickable over other elements
                        className="absolute inset-0 w-full h-full opacity-0 cursor-pointer z-50"
                        onChange={onUpload}
                        accept="image/png, image/jpeg, image/jpg"
                    />
                    <div className="w-10 h-10 mb-3 rounded-full bg-white shadow-sm flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                        <svg className={`w-5 h-5 ${errorMessage ? 'text-red-400' : 'text-gray-400 group-hover:text-professional-blue'}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                        </svg>
                    </div>
                    <p className={`text-sm font-medium ${errorMessage ? 'text-red-500' : 'text-gray-500 group-hover:text-professional-blue'}`}>
                        {errorMessage ? 'Upload Failed' : 'Click to upload document'}
                    </p>
                    <p className="text-xs text-gray-400 mt-1">JPG or PNG only (Max 5MB)</p>
                </div>
            ) : (
                <div className="flex items-center justify-between p-4 border border-blue-100 bg-blue-50 rounded-xl">
                    <div className="flex items-center overflow-hidden">
                        <div className="w-10 h-10 rounded-lg bg-white flex items-center justify-center text-professional-blue flex-shrink-0">
                            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg>
                        </div>
                        <div className="ml-3 truncate">
                            <p className="text-sm font-medium text-gray-900 truncate">{file.name}</p>
                            <p className="text-xs text-gray-500">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
                        </div>
                    </div>
                    <button
                        type="button"
                        onClick={onRemove}
                        className="ml-4 text-gray-400 hover:text-red-500 p-2 rounded-full hover:bg-red-50 transition-colors"
                    >
                        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" /></svg>
                    </button>
                </div>
            )}
            {errorMessage && (
                <p className="text-red-500 text-xs mt-2 flex items-center">
                    <svg className="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                    {errorMessage}
                </p>
            )}
        </div>
    );
};

const Step2DocumentUpload = ({ formData, handleChange, onNext, onBack }) => {
    const [errors, setErrors] = useState({});

    const countries = ["India", "Australia", "UAE", "UK"];
    const isNRI = formData.country && formData.country !== "India";

    // --- NEW HANDLER FOR CITIZENSHIP TOGGLE ---
    const handleCitizenshipChange = (status) => {
        // 1. Update the citizenship status
        handleChange('isIndianCitizen', status);

        // 2. Reset ALL document fields to default (null)
        // This clears the UI state of all FileUploadBoxes
        handleChange('doc_passport', null);
        handleChange('doc_pan', null);
        handleChange('doc_aadhar', null);
        handleChange('doc_president_cert', null);
        handleChange('doc_oci', null);

        // 3. Clear any existing errors so the UI looks fresh
        setErrors({});
    };

    const handleValidateAndNext = () => {
        let newErrors = {};
        let isValid = true;

        if (!formData.country) {
            newErrors.country = "Please select a country";
            isValid = false;
        }

        if (isNRI && formData.isIndianCitizen === undefined) {
            newErrors.citizenship = "Please specify your citizenship status";
            isValid = false;
        }

        if (formData.country === "India") {
            if (!formData.doc_aadhar) { newErrors.doc_aadhar = "Document required"; isValid = false; }
            if (!formData.doc_pan) { newErrors.doc_pan = "Document required"; isValid = false; }
        }

        if (isNRI) {
            if (formData.isIndianCitizen === "yes") {
                if (!formData.doc_passport) { newErrors.doc_passport = "Document required"; isValid = false; }
                if (!formData.doc_pan) { newErrors.doc_pan = "Document required"; isValid = false; }
                if (!formData.doc_president_cert) { newErrors.doc_president_cert = "Document required"; isValid = false; }
                if (!formData.doc_aadhar) { newErrors.doc_aadhar = "Document required"; isValid = false; }
            }
            else if (formData.isIndianCitizen === "no") {
                if (!formData.doc_passport) { newErrors.doc_passport = "Document required"; isValid = false; }
                if (!formData.doc_oci) { newErrors.doc_oci = "Document required"; isValid = false; }
            }
        }

        setErrors(newErrors);

        if (isValid) {
            onNext();
        } else {
            window.scrollTo({ top: 100, behavior: 'smooth' });
        }
    };

    const handleFileUpload = (field, e) => {
        const file = e.target.files[0];

        if (file) {
            const validTypes = ['image/jpeg', 'image/png', 'image/jpg'];
            if (!validTypes.includes(file.type)) {
                setErrors(prev => ({ ...prev, [field]: "Invalid format. Only JPG/PNG allowed." }));
                return;
            }

            const maxSize = 5 * 1024 * 1024;
            if (file.size > maxSize) {
                setErrors(prev => ({ ...prev, [field]: "File size exceeds 5MB limit." }));
                return;
            }

            handleChange(field, file);
            setErrors(prev => ({ ...prev, [field]: null }));
        }
    };

    const handleRemoveFile = (field) => {
        handleChange(field, null);
    };

    return (
        <div className="fade-in">
            <div className="text-center mb-8">
                <h2 className="text-2xl font-bold text-gray-900">Document Upload</h2>
                <p className="text-sm text-gray-500 mt-1">Please upload valid government issued documents.</p>
            </div>

            <div className="max-w-xl mx-auto">
                {/* Country Selection */}
                <div className="mb-6">
                    <label className="block text-sm font-medium text-gray-700 mb-2">Select Country of Residence <span className="text-red-500">*</span></label>
                    <select
                        value={formData.country || ""}
                        onChange={(e) => handleChange('country', e.target.value)}
                        className={`w-full p-3 bg-gray-50 border rounded-xl focus:ring-professional-blue focus:border-professional-blue outline-none transition-colors ${errors.country ? 'border-red-300 bg-red-50' : 'border-gray-200'}`}
                    >
                        <option value="">-- Select Country --</option>
                        {countries.map(c => <option key={c} value={c}>{c}</option>)}
                    </select>
                    {errors.country && <p className="text-red-500 text-xs mt-1">{errors.country}</p>}
                </div>

                {/* NRI Specific Question: Citizenship */}
                {isNRI && (
                    <div className="mb-8 p-4 bg-blue-50 rounded-xl border border-blue-100 slide-up">
                        <label className="block text-sm font-medium text-gray-900 mb-3">Are you a Citizen of India?</label>
                        <div className="flex space-x-6">
                            <label className="flex items-center cursor-pointer group">
                                <input
                                    type="radio"
                                    name="citizen"
                                    value="yes"
                                    checked={formData.isIndianCitizen === "yes"}
                                    // Use new handler here
                                    onChange={() => handleCitizenshipChange("yes")}
                                    className="w-5 h-5 text-professional-blue focus:ring-professional-blue border-gray-300"
                                />
                                <span className="ml-2 text-gray-700 group-hover:text-gray-900">Yes, I am a Citizen</span>
                            </label>
                            <label className="flex items-center cursor-pointer group">
                                <input
                                    type="radio"
                                    name="citizen"
                                    value="no"
                                    checked={formData.isIndianCitizen === "no"}
                                    // Use new handler here
                                    onChange={() => handleCitizenshipChange("no")}
                                    className="w-5 h-5 text-professional-blue focus:ring-professional-blue border-gray-300"
                                />
                                <span className="ml-2 text-gray-700 group-hover:text-gray-900">No, I am not</span>
                            </label>
                        </div>
                        {errors.citizenship && <p className="text-red-500 text-xs mt-2">{errors.citizenship}</p>}
                    </div>
                )}

                {/* Dynamic Document List */}
                <div className="space-y-6 mt-8">

                    {/* CASE 1: INDIA */}
                    {formData.country === "India" && (
                        <div className="slide-up">
                            <FileUploadBox
                                label="Aadhar Card"
                                required
                                file={formData.doc_aadhar}
                                errorMessage={errors.doc_aadhar}
                                onUpload={(e) => handleFileUpload('doc_aadhar', e)}
                                onRemove={() => handleRemoveFile('doc_aadhar')}
                            />
                            <FileUploadBox
                                label="PAN Card"
                                required
                                file={formData.doc_pan}
                                errorMessage={errors.doc_pan}
                                onUpload={(e) => handleFileUpload('doc_pan', e)}
                                onRemove={() => handleRemoveFile('doc_pan')}
                            />
                        </div>
                    )}

                    {/* CASE 2a: NRI - Citizen */}
                    {isNRI && formData.isIndianCitizen === "yes" && (
                        <div className="slide-up">
                            <FileUploadBox
                                label="Passport"
                                required
                                file={formData.doc_passport}
                                errorMessage={errors.doc_passport}
                                onUpload={(e) => handleFileUpload('doc_passport', e)}
                                onRemove={() => handleRemoveFile('doc_passport')}
                            />
                            <FileUploadBox
                                label="PAN Card"
                                required
                                file={formData.doc_pan}
                                errorMessage={errors.doc_pan}
                                onUpload={(e) => handleFileUpload('doc_pan', e)}
                                onRemove={() => handleRemoveFile('doc_pan')}
                            />
                            <FileUploadBox
                                label="Visa / Work Permit / Residency Proof"
                                required
                                file={formData.doc_president_cert}
                                errorMessage={errors.doc_president_cert}
                                onUpload={(e) => handleFileUpload('doc_president_cert', e)}
                                onRemove={() => handleRemoveFile('doc_president_cert')}
                            />
                            <FileUploadBox
                                label="Aadhar Card"
                                required
                                file={formData.doc_aadhar}
                                errorMessage={errors.doc_aadhar}
                                onUpload={(e) => handleFileUpload('doc_aadhar', e)}
                                onRemove={() => handleRemoveFile('doc_aadhar')}
                            />
                        </div>
                    )}

                    {/* CASE 2b: NRI - Non-Citizen */}
                    {isNRI && formData.isIndianCitizen === "no" && (
                        <div className="slide-up">
                            <FileUploadBox
                                label="Passport"
                                required
                                file={formData.doc_passport}
                                errorMessage={errors.doc_passport}
                                onUpload={(e) => handleFileUpload('doc_passport', e)}
                                onRemove={() => handleRemoveFile('doc_passport')}
                            />
                            <FileUploadBox
                                label="OCI Card"
                                required
                                file={formData.doc_oci}
                                errorMessage={errors.doc_oci}
                                onUpload={(e) => handleFileUpload('doc_oci', e)}
                                onRemove={() => handleRemoveFile('doc_oci')}
                            />
                            <FileUploadBox
                                label="PAN Card"
                                optional
                                file={formData.doc_pan}
                                errorMessage={errors.doc_pan}
                                onUpload={(e) => handleFileUpload('doc_pan', e)}
                                onRemove={() => handleRemoveFile('doc_pan')}
                            />
                            <FileUploadBox
                                label="Aadhar Card"
                                optional
                                file={formData.doc_aadhar}
                                errorMessage={errors.doc_aadhar}
                                onUpload={(e) => handleFileUpload('doc_aadhar', e)}
                                onRemove={() => handleRemoveFile('doc_aadhar')}
                            />
                        </div>
                    )}

                </div>
            </div>

            {/* Navigation Buttons */}
            <div className="flex items-center justify-between mt-10 pt-6 border-t border-gray-100">
                <button
                    onClick={onBack}
                    className="text-gray-500 hover:text-gray-900 font-medium px-6 py-3 rounded-xl hover:bg-gray-50 transition-all duration-300"
                >
                    Back
                </button>

                <button
                    onClick={handleValidateAndNext}
                    className="bg-professional-blue hover:bg-professional-blue-hover text-white font-semibold py-3 px-8 rounded-xl transition-all duration-300 transform hover:-translate-y-0.5 shadow-lg flex items-center"
                >
                    Continue
                    <svg className="w-5 h-5 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M14 5l7 7m0 0l-7 7m7-7H3" />
                    </svg>
                </button>
            </div>
        </div>
    );
};

export default Step2DocumentUpload;