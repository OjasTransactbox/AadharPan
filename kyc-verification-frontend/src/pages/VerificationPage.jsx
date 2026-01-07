import React, { useState } from 'react';
import Stepper from '../components/Stepper';
import Step1PersonalDetails from '../components/steps/Step1PersonalDetails';
import Step2DocumentUpload from '../components/steps/Step2DocumentUpload';
import Step3LivenessCheck from '../components/steps/Step3LivenessCheck';
import { registerUser, submitLiveness } from '../api/kycService';

const VerificationPage = () => {
    const [currentStep, setCurrentStep] = useState(1);
    const [registeredUserId, setRegisteredUserId] = useState(null);
    const [isSubmitted, setIsSubmitted] = useState(false);

    // Loading & Error States
    const [isLoading, setIsLoading] = useState(false);
    const [errorMsg, setErrorMsg] = useState("");

    const [formData, setFormData] = useState({
        // Step 1 Data
        firstName: '', lastName: '', dob: '', phone: '', address1: '', city: '', zipCode: '',
        // Step 2 Data
        country: '', isIndianCitizen: undefined,
        doc_aadhar: null, doc_pan: null,
        // Step 3 Data
        livenessVideo: null, livenessImage: null
    });

    const steps = ["Personal Details", "Document Upload", "Liveness Check"];


    const handleFormDataChange = (field, value) => {
        setFormData(prev => ({ ...prev, [field]: value }));
    };

    const handleBackStep = () => {
        if (currentStep > 1) {
            setCurrentStep(prev => prev - 1);
            window.scrollTo(0, 0);
            setErrorMsg("");
        }
    };

    // --- STEP 1 HANDLER: Local Save Only ---
    const handleStep1Submit = () => {
        console.log("Step 1 Data collected:", formData);
        setCurrentStep(2);
        window.scrollTo(0, 0);
    };

    // --- STEP 2 HANDLER: Call /api/register ---
    const handleStep2Submit = async () => {
        setIsLoading(true);
        setErrorMsg("");
        try {
            console.log("Submitting Personal Info + Documents...");

            const response = await registerUser(formData);
            console.log("Registration Response:", response);

            if (response.userId) {
                setRegisteredUserId(response.userId);
            }

            setCurrentStep(3);
            window.scrollTo(0, 0);
        } catch (error) {
            console.error("Step 2 Error:", error);
            setErrorMsg(error.message || "Failed to register. Please check your inputs.");
        } finally {
            setIsLoading(false);
        }
    };

    // --- STEP 3 HANDLER: Call /api/liveness ---
    const handleFinalSubmit = async (data) => {
        setIsLoading(true);
        setErrorMsg("");

        const videoBlob = data.video;
        const imageFile = data.image;

        if (videoBlob) handleFormDataChange('livenessVideo', videoBlob);
        if (imageFile) handleFormDataChange('livenessImage', imageFile);

        try {
            console.log("Submitting Liveness Check...");
            const response = await submitLiveness(videoBlob, imageFile);
            console.log("Liveness Result:", response);

            setIsSubmitted(true);
            window.scrollTo(0, 0);
        } catch (error) {
            console.error("Step 3 Error:", error);
            setErrorMsg("Liveness check failed or timed out. Please try again.");
        } finally {
            setIsLoading(false);
        }
    };

    // --- LOADING OVERLAY ---
    if (isLoading) {
        return (
            <div className="min-h-screen bg-faint-grey flex flex-col items-center justify-center p-4">
                <div className="bg-white p-8 rounded-2xl shadow-xl text-center">
                    <svg className="animate-spin h-10 w-10 text-professional-blue mx-auto mb-4" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    <h3 className="text-xl font-bold text-gray-900">Processing...</h3>
                    <p className="text-gray-500 mt-2">
                        {currentStep === 2 ? "Registering & Extracting Data..." : "Verifying Liveness..."}
                    </p>
                </div>
            </div>
        );
    }

    // --- SUCCESS SCREEN (CLEAN) ---
    if (isSubmitted) {
        return (
            <div className="min-h-screen bg-faint-grey flex items-center justify-center p-4">
                <div className="bg-white rounded-2xl shadow-xl p-10 max-w-md w-full text-center fade-in">
                    <div className="w-20 h-20 bg-green-100 text-green-600 rounded-full flex items-center justify-center mx-auto mb-6">
                        <svg className="w-10 h-10" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" /></svg>
                    </div>
                    <h2 className="text-2xl font-bold text-gray-900 mb-2">Verification Complete!</h2>
                    <p className="text-gray-600 mb-6">Your application has been processed successfully. We will notify you once the review is final.</p>

                    <button onClick={() => window.location.href = '/'} className="text-professional-blue font-medium hover:underline">Return to Home</button>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-faint-grey py-10 px-4">
            <div className="max-w-3xl mx-auto">
                <div className="mb-8 text-center">
                    <h1 className="text-3xl font-bold text-gray-900">Identity Verification</h1>
                    <p className="text-gray-600 mt-2">Complete the steps below to verify your account</p>
                </div>

                {errorMsg && (
                    <div className="mb-6 bg-red-100 border-l-4 border-red-500 text-red-700 p-4 rounded relative">
                        <span className="block sm:inline">{errorMsg}</span>
                    </div>
                )}

                <div className="mb-10">
                    <Stepper currentStep={currentStep} steps={steps} />
                </div>

                <div className="bg-white rounded-2xl card-shadow p-6 md:p-10 relative overflow-hidden min-h-[500px]">
                    <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-professional-blue to-blue-400"></div>

                    {currentStep === 1 && (
                        <Step1PersonalDetails
                            formData={formData}
                            handleChange={handleFormDataChange}
                            onNext={handleStep1Submit}
                        />
                    )}

                    {currentStep === 2 && (
                        <Step2DocumentUpload
                            formData={formData}
                            handleChange={handleFormDataChange}
                            onNext={handleStep2Submit}
                            onBack={handleBackStep}
                        />
                    )}

                    {currentStep === 3 && (
                        <Step3LivenessCheck
                            onBack={handleBackStep}
                            onComplete={handleFinalSubmit}
                        />
                    )}
                </div>

                <div className="mt-6 text-center text-xs text-gray-400">
                    <p>Your data is encrypted and stored securely.</p>
                </div>
            </div>
        </div>
    );
};

export default VerificationPage;