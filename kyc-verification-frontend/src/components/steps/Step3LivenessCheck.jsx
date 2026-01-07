// import React, { useState, useRef, useEffect } from 'react';

// // GLOBAL TRACKER
// let activeGlobalStream = null;

// const Step3LivenessCheck = ({ onBack, onComplete }) => {
//     const [isRecording, setIsRecording] = useState(false);
//     const [recordedBlob, setRecordedBlob] = useState(null);

//     // NEW: State to store the auto-captured selfie
//     const [selfieBlob, setSelfieBlob] = useState(null);

//     const [actionPrompt, setActionPrompt] = useState("Align your face in the oval to start");
//     const [stream, setStream] = useState(null);
//     const [timeLeft, setTimeLeft] = useState(0);

//     const videoRef = useRef(null);
//     const mediaRecorderRef = useRef(null);
//     const chunksRef = useRef([]);
//     const timerIntervalRef = useRef(null);
//     const actionIntervalRef = useRef(null);
//     const isMounted = useRef(true);

//     // 1. LIFECYCLE MANAGEMENT
//     useEffect(() => {
//         isMounted.current = true;
//         return () => {
//             isMounted.current = false;
//             stopAllTracks();
//         };
//     }, []);

//     // 2. AUTO-START CAMERA
//     useEffect(() => {
//         if (!recordedBlob) {
//             initCamera();
//         }
//     }, [recordedBlob]);

//     const stopAllTracks = () => {
//         if (activeGlobalStream) {
//             activeGlobalStream.getTracks().forEach(track => {
//                 track.stop();
//                 track.enabled = false;
//             });
//             activeGlobalStream = null;
//         }
//         if (stream) {
//             stream.getTracks().forEach(track => track.stop());
//         }
//         if (videoRef.current) {
//             videoRef.current.srcObject = null;
//         }
//         if (timerIntervalRef.current) clearInterval(timerIntervalRef.current);
//         if (actionIntervalRef.current) clearInterval(actionIntervalRef.current);

//         if (isMounted.current) {
//             setStream(null);
//         }
//     };

//     const initCamera = async () => {
//         try {
//             stopAllTracks();
//             const mediaStream = await navigator.mediaDevices.getUserMedia({
//                 video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } },
//                 audio: false
//             });

//             if (!isMounted.current) {
//                 mediaStream.getTracks().forEach(track => track.stop());
//                 return;
//             }

//             if (activeGlobalStream) {
//                 activeGlobalStream.getTracks().forEach(track => track.stop());
//             }

//             activeGlobalStream = mediaStream;
//             setStream(mediaStream);

//             if (videoRef.current) {
//                 videoRef.current.srcObject = mediaStream;
//             }
//         } catch (err) {
//             console.error("Camera access denied:", err);
//             if (isMounted.current) {
//                 setActionPrompt("Camera access denied. Please allow permissions.");
//             }
//         }
//     };

//     const captureSnapshot = () => {
//         if (!videoRef.current) return;

//         const canvas = document.createElement('canvas');
//         const video = videoRef.current;

//         canvas.width = video.videoWidth;
//         canvas.height = video.videoHeight;

//         const ctx = canvas.getContext('2d');
//         ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

//         canvas.toBlob((blob) => {
//             if (blob) {
//                 console.log("Auto-captured selfie size:", blob.size);
//                 setSelfieBlob(blob);
//             }
//         }, 'image/jpeg', 0.95);
//     };

//     // --- UPDATED ACTION SEQUENCE ---
//     const getFixedActions = () => {
//         // Fixed sequence as requested
//         return [
//             "Turn head LEFT 👈",
//             "Turn head RIGHT 👉",
//             "Blink eyes 3 times 👁️"
//         ];
//     };

//     const startRecording = () => {
//         if (!activeGlobalStream) return;

//         captureSnapshot();

//         const mimeType = MediaRecorder.isTypeSupported("video/webm;codecs=vp9") ? "video/webm;codecs=vp9" : "video/webm";
//         const mediaRecorder = new MediaRecorder(activeGlobalStream, { mimeType });
//         mediaRecorderRef.current = mediaRecorder;
//         chunksRef.current = [];

//         mediaRecorder.ondataavailable = (e) => {
//             if (e.data.size > 0) chunksRef.current.push(e.data);
//         };

//         mediaRecorder.onstop = () => {
//             const blob = new Blob(chunksRef.current, { type: mimeType });
//             if (isMounted.current) {
//                 setRecordedBlob(blob);
//                 setIsRecording(false);
//                 setActionPrompt("Verification Complete! ✅");
//             }
//             stopAllTracks();
//         };

//         mediaRecorder.start();
//         setIsRecording(true);
//         setTimeLeft(15);

//         // USE FIXED ACTIONS HERE
//         const actions = getFixedActions();
//         let currentActionIndex = 0;
//         setActionPrompt(actions[0]);

//         actionIntervalRef.current = setInterval(() => {
//             currentActionIndex++;
//             if (currentActionIndex < actions.length) {
//                 setActionPrompt(actions[currentActionIndex]);
//             } else {
//                 setActionPrompt("Hold still...");
//             }
//         }, 3000); // Changes action every 3 seconds

//         timerIntervalRef.current = setInterval(() => {
//             setTimeLeft(prev => {
//                 if (prev <= 1) {
//                     if (mediaRecorder.state === 'recording') {
//                         mediaRecorder.stop();
//                     }
//                     return 0;
//                 }
//                 return prev - 1;
//             });
//         }, 1000);
//     };

//     const handleRetake = () => {
//         setRecordedBlob(null);
//         setSelfieBlob(null);
//         setActionPrompt("Align your face in the oval to start");
//         setIsRecording(false);
//     };

//     const handleBack = () => {
//         stopAllTracks();
//         onBack();
//     };

//     const handleSubmit = () => {
//         stopAllTracks();
//         onComplete({
//             video: recordedBlob,
//             image: selfieBlob
//         });
//     };

//     return (
//         <div className="fade-in">
//             <div className="text-center mb-6">
//                 <h2 className="text-2xl font-bold text-gray-900">Video Liveness Check</h2>
//                 <p className="text-sm text-gray-500 mt-1">Please follow the instructions to verify your identity.</p>
//             </div>

//             <div className="max-w-md mx-auto">
//                 <div className="relative rounded-2xl overflow-hidden bg-gray-900 shadow-2xl aspect-[3/4] md:aspect-video border-2 border-gray-200 mb-6">
//                     {!recordedBlob ? (
//                         <video
//                             ref={videoRef}
//                             autoPlay
//                             playsInline
//                             muted
//                             className={`w-full h-full object-cover transform scale-x-[-1] transition-opacity duration-500 ${!stream ? 'opacity-0' : 'opacity-100'}`}
//                         />
//                     ) : (
//                         <div className="w-full h-full flex items-center justify-center bg-gray-100 relative">
//                             <div className="absolute inset-0 bg-gray-900 flex items-center justify-center">
//                                 <p className="text-white opacity-50">Video Recorded</p>
//                             </div>
//                             <div className="relative z-10 text-center bg-white/90 backdrop-blur p-6 rounded-2xl shadow-lg">
//                                 <div className="w-16 h-16 bg-green-100 text-green-600 rounded-full flex items-center justify-center mx-auto mb-3">
//                                     <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" /></svg>
//                                 </div>
//                                 <p className="font-bold text-gray-900">Capture Successful</p>
//                                 <div className="mt-2 text-xs text-gray-500">
//                                     <p>Video: {(recordedBlob.size / 1024 / 1024).toFixed(2)} MB</p>
//                                     {selfieBlob && <p>Auto-Image: {(selfieBlob.size / 1024).toFixed(0)} KB</p>}
//                                 </div>
//                             </div>
//                         </div>
//                     )}

//                     {!recordedBlob && stream && (
//                         <div className="absolute inset-0 z-10">
//                             <div className="absolute inset-0 flex items-center justify-center">
//                                 <div className={`relative w-64 h-80 md:w-72 md:h-96 rounded-[50%] border-4 transition-colors duration-300 ${isRecording ? 'border-green-500' : 'border-white/50'} shadow-[0_0_0_1000px_rgba(0,0,0,0.85)]`}>
//                                     {isRecording && (
//                                         <div className="absolute inset-0 overflow-hidden rounded-[50%]">
//                                             <div className="w-full h-1 bg-green-500/50 shadow-[0_0_15px_rgba(34,197,94,0.8)] animate-scan-y"></div>
//                                         </div>
//                                     )}
//                                     {!isRecording && (
//                                         <div className="absolute -bottom-12 left-0 right-0 text-center">
//                                             <p className="text-white/80 text-sm font-medium">Position face here</p>
//                                         </div>
//                                     )}
//                                 </div>
//                             </div>
//                             <div className="absolute top-4 right-4 z-20">
//                                 {isRecording ? (
//                                     <div className="flex items-center bg-red-600/90 backdrop-blur text-white px-3 py-1.5 rounded-full text-xs font-bold animate-pulse shadow-lg">
//                                         <div className="w-2 h-2 bg-white rounded-full mr-2"></div>
//                                         REC {timeLeft}s
//                                     </div>
//                                 ) : (
//                                     <div className="flex items-center bg-black/50 backdrop-blur text-white px-3 py-1.5 rounded-full text-xs font-medium border border-white/20">
//                                         <div className="w-2 h-2 bg-green-500 rounded-full mr-2"></div>
//                                         Camera Active
//                                     </div>
//                                 )}
//                             </div>
//                         </div>
//                     )}

//                     {!stream && !recordedBlob && (
//                         <div className="absolute inset-0 flex items-center justify-center bg-gray-900 text-white">
//                             <svg className="animate-spin h-8 w-8 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
//                                 <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
//                                 <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
//                             </svg>
//                         </div>
//                     )}
//                 </div>

//                 <div className={`text-center p-4 rounded-xl border mb-6 transition-all duration-300 min-h-[5rem] flex items-center justify-center flex-col ${isRecording ? 'bg-blue-50 border-professional-blue shadow-lg scale-105' : 'bg-white border-gray-200'}`}>
//                     <p className={`text-lg font-bold transition-all duration-300 ${isRecording ? 'text-professional-blue text-xl' : 'text-gray-700'}`}>
//                         {actionPrompt}
//                     </p>
//                     {isRecording && <p className="text-xs text-blue-400 mt-1 font-medium">Keep your face within the frame</p>}
//                 </div>

//                 <div className="flex flex-col gap-3">
//                     {!isRecording && !recordedBlob && (
//                         <button
//                             onClick={startRecording}
//                             disabled={!stream}
//                             className="w-full bg-professional-blue hover:bg-professional-blue-hover text-white font-semibold py-4 px-6 rounded-xl shadow-lg transition-all duration-300 hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
//                         >
//                             <div className="w-3 h-3 bg-red-500 rounded-full mr-3 animate-pulse"></div>
//                             Start Video Verification
//                         </button>
//                     )}

//                     {isRecording && (
//                         <button disabled className="w-full bg-gray-100 text-gray-400 font-semibold py-4 px-6 rounded-xl border border-gray-200 cursor-not-allowed">
//                             Recording... Follow Instructions
//                         </button>
//                     )}

//                     {recordedBlob && (
//                         <button
//                             onClick={handleRetake}
//                             className="w-full bg-white border-2 border-gray-200 text-gray-700 hover:border-gray-300 hover:bg-gray-50 font-semibold py-3 px-6 rounded-xl transition-all duration-300"
//                         >
//                             Retake Video
//                         </button>
//                     )}
//                 </div>
//             </div>

//             <div className="flex items-center justify-between mt-10 pt-6 border-t border-gray-100">
//                 <button
//                     onClick={handleBack}
//                     className="text-gray-500 hover:text-gray-900 font-medium px-6 py-3 rounded-xl hover:bg-gray-50 transition-all duration-300"
//                 >
//                     Back
//                 </button>

//                 <button
//                     onClick={handleSubmit}
//                     disabled={!recordedBlob}
//                     className={`font-semibold py-3 px-8 rounded-xl transition-all duration-300 transform shadow-lg flex items-center
//                 ${!recordedBlob
//                             ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
//                             : 'bg-green-600 hover:bg-green-700 text-white hover:-translate-y-0.5'}`}
//                 >
//                     Submit KYC
//                     <svg className="w-5 h-5 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
//                         <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" />
//                     </svg>
//                 </button>
//             </div>

//             <style>{`
//             @keyframes scan-y {
//                 0%, 100% { transform: translateY(0); opacity: 0; }
//                 10% { opacity: 1; }
//                 50% { transform: translateY(320px); }
//                 90% { opacity: 1; }
//             }
//             .animate-scan-y {
//                 animation: scan-y 2s linear infinite;
//             }
//         `}</style>
//         </div>
//     );
// };

// export default Step3LivenessCheck;

import React, { useState, useRef, useEffect } from 'react';

// GLOBAL TRACKER
let activeGlobalStream = null;

const Step3LivenessCheck = ({ onBack, onComplete }) => {
    // --- STATE MANAGEMENT ---
    const [stepPhase, setStepPhase] = useState('selfie'); // 'selfie' | 'video'
    
    // Selfie State
    const [selfieBlob, setSelfieBlob] = useState(null);
    const [selfiePreviewUrl, setSelfiePreviewUrl] = useState(null);

    // Video State
    const [isRecording, setIsRecording] = useState(false);
    const [recordedBlob, setRecordedBlob] = useState(null);
    const [timeLeft, setTimeLeft] = useState(0);
    const [actionPrompt, setActionPrompt] = useState("Align your face in the oval");

    // Camera State
    const [stream, setStream] = useState(null);

    // Refs
    const videoRef = useRef(null);
    const mediaRecorderRef = useRef(null);
    const chunksRef = useRef([]);
    const timerIntervalRef = useRef(null);
    const actionIntervalRef = useRef(null);
    const isMounted = useRef(true);

    // 1. LIFECYCLE: Init & Cleanup
    useEffect(() => {
        isMounted.current = true;
        // Start camera on mount
        initCamera();

        return () => {
            isMounted.current = false;
            stopAllTracks();
            if (selfiePreviewUrl) URL.revokeObjectURL(selfiePreviewUrl);
        };
    }, []);

    // 2. RE-ATTACH STREAM ON PHASE CHANGE
    useEffect(() => {
        if (stream && videoRef.current && !videoRef.current.srcObject) {
            videoRef.current.srcObject = stream;
        }
    }, [stepPhase, stream, selfieBlob, recordedBlob]);

    const stopAllTracks = () => {
        if (activeGlobalStream) {
            activeGlobalStream.getTracks().forEach(track => {
                track.stop();
                track.enabled = false;
            });
            activeGlobalStream = null;
        }
        if (stream) stream.getTracks().forEach(track => track.stop());
        if (videoRef.current) videoRef.current.srcObject = null;
        
        if (timerIntervalRef.current) clearInterval(timerIntervalRef.current);
        if (actionIntervalRef.current) clearInterval(actionIntervalRef.current);

        if (isMounted.current) setStream(null);
    };

    const initCamera = async () => {
        try {
            // Don't stop tracks if we already have a global stream running
            if (!activeGlobalStream) {
                const mediaStream = await navigator.mediaDevices.getUserMedia({
                    video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } },
                    audio: false
                });
                activeGlobalStream = mediaStream;
            }

            if (!isMounted.current) {
                activeGlobalStream.getTracks().forEach(track => track.stop());
                return;
            }

            setStream(activeGlobalStream);
            if (videoRef.current) {
                videoRef.current.srcObject = activeGlobalStream;
            }
        } catch (err) {
            console.error("Camera access denied:", err);
            setActionPrompt("Camera access denied.");
        }
    };

    // --- PHASE 1: SELFIE LOGIC ---
    const handleTakeSelfie = () => {
        if (!videoRef.current) return;

        const canvas = document.createElement('canvas');
        const video = videoRef.current;
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;

        const ctx = canvas.getContext('2d');
        // Flip horizontally to match user experience (mirror)
        ctx.translate(canvas.width, 0);
        ctx.scale(-1, 1);
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

        canvas.toBlob((blob) => {
            if (blob) {
                setSelfieBlob(blob);
                const url = URL.createObjectURL(blob);
                setSelfiePreviewUrl(url);
            }
        }, 'image/jpeg', 0.95);
    };

    const handleRetakeSelfie = () => {
        setSelfieBlob(null);
        if (selfiePreviewUrl) URL.revokeObjectURL(selfiePreviewUrl);
        setSelfiePreviewUrl(null);
    };

    const handleConfirmSelfie = () => {
        setStepPhase('video'); // Move to Step 2
        setActionPrompt("Align face for video check");
    };

    // --- PHASE 2: VIDEO LOGIC ---
    const getFixedActions = () => [
        "Turn head LEFT 👈",
        "Turn head RIGHT 👉",
        "Blink eyes 3 times 👁️"
    ];

    const startRecording = () => {
        if (!activeGlobalStream) return;

        const mimeType = MediaRecorder.isTypeSupported("video/webm;codecs=vp9") ? "video/webm;codecs=vp9" : "video/webm";
        const mediaRecorder = new MediaRecorder(activeGlobalStream, { mimeType });
        mediaRecorderRef.current = mediaRecorder;
        chunksRef.current = [];

        mediaRecorder.ondataavailable = (e) => {
            if (e.data.size > 0) chunksRef.current.push(e.data);
        };

        mediaRecorder.onstop = () => {
            const blob = new Blob(chunksRef.current, { type: mimeType });
            if (isMounted.current) {
                setRecordedBlob(blob);
                setIsRecording(false);
                setActionPrompt("Verification Complete! ✅");
            }
        };

        mediaRecorder.start();
        setIsRecording(true);
        setTimeLeft(18);

        const actions = getFixedActions();
        let currentActionIndex = 0;
        setActionPrompt(actions[0]);

        actionIntervalRef.current = setInterval(() => {
            currentActionIndex++;
            if (currentActionIndex < actions.length) {
                setActionPrompt(actions[currentActionIndex]);
            } else {
                setActionPrompt("Hold still...");
            }
        }, 3000);

        timerIntervalRef.current = setInterval(() => {
            setTimeLeft(prev => {
                if (prev <= 1) {
                    if (mediaRecorder.state === 'recording') mediaRecorder.stop();
                    return 0;
                }
                return prev - 1;
            });
        }, 1000);
    };

    const handleRetakeVideo = () => {
        setRecordedBlob(null);
        setActionPrompt("Align face for video check");
        setIsRecording(false);
        // Clear intervals
        if (timerIntervalRef.current) clearInterval(timerIntervalRef.current);
        if (actionIntervalRef.current) clearInterval(actionIntervalRef.current);
    };

    // --- FINAL SUBMISSION ---
    const handleBack = () => {
        stopAllTracks();
        onBack();
    };

    const handleSubmit = () => {
        stopAllTracks();
        onComplete({
            video: recordedBlob,
            image: selfieBlob // Now explicitly captured in Phase 1
        });
    };

    return (
        <div className="fade-in">
            {/* Header Text Changes based on Phase */}
            <div className="text-center mb-6">
                <h2 className="text-2xl font-bold text-gray-900">
                    {stepPhase === 'selfie' ? "Step 1: Capture Selfie" : "Step 2: Liveness Video"}
                </h2>
                <p className="text-sm text-gray-500 mt-1">
                    {stepPhase === 'selfie' 
                        ? "Take a clear photo of your face." 
                        : "Follow the instructions to prove you are real."}
                </p>
            </div>

            <div className="max-w-md mx-auto">
                {/* --- MEDIA CONTAINER --- */}
                <div className="relative rounded-2xl overflow-hidden bg-gray-900 shadow-2xl aspect-[3/4] md:aspect-video border-2 border-gray-200 mb-6">
                    
                    {/* 1. SELFIE PREVIEW (Static Image) */}
                    {stepPhase === 'selfie' && selfiePreviewUrl && (
                        <img 
                            src={selfiePreviewUrl} 
                            alt="Selfie Preview" 
                            className="w-full h-full object-cover transform scale-x-[-1]" 
                        />
                    )}

                    {/* 2. VIDEO PREVIEW (Live Stream) - Used for both Selfie taking and Video recording */}
                    {((stepPhase === 'selfie' && !selfiePreviewUrl) || (stepPhase === 'video' && !recordedBlob)) && (
                        <video
                            ref={videoRef}
                            autoPlay
                            playsInline
                            muted
                            className={`w-full h-full object-cover transform scale-x-[-1] transition-opacity duration-500 ${!stream ? 'opacity-0' : 'opacity-100'}`}
                        />
                    )}

                    {/* 3. RECORDED VIDEO SUCCESS STATE */}
                    {stepPhase === 'video' && recordedBlob && (
                         <div className="w-full h-full flex items-center justify-center bg-gray-100 relative">
                             <div className="text-center">
                                 <div className="w-16 h-16 bg-green-100 text-green-600 rounded-full flex items-center justify-center mx-auto mb-3">
                                     <svg className="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" /></svg>
                                 </div>
                                 <p className="font-bold text-gray-900">Video Captured</p>
                                 <p className="text-xs text-gray-500">{(recordedBlob.size / 1024 / 1024).toFixed(2)} MB</p>
                             </div>
                         </div>
                    )}

                    {/* OVERLAYS */}
                    {!recordedBlob && !selfiePreviewUrl && stream && (
                        <div className="absolute inset-0 z-10 pointer-events-none">
                            <div className="absolute inset-0 flex items-center justify-center">
                                <div className={`relative w-64 h-80 md:w-72 md:h-96 rounded-[50%] border-4 transition-colors duration-300 ${isRecording ? 'border-green-500' : 'border-white/50'} shadow-[0_0_0_1000px_rgba(0,0,0,0.85)]`}>
                                    {isRecording && (
                                        <div className="absolute inset-0 overflow-hidden rounded-[50%]">
                                            <div className="w-full h-1 bg-green-500/50 shadow-[0_0_15px_rgba(34,197,94,0.8)] animate-scan-y"></div>
                                        </div>
                                    )}
                                    {!isRecording && (
                                        <div className="absolute -bottom-12 left-0 right-0 text-center">
                                            <p className="text-white/80 text-sm font-medium">Position face here</p>
                                        </div>
                                    )}
                                </div>
                            </div>
                            
                            {/* Recording Timer Badge (Only in Video Phase) */}
                            {stepPhase === 'video' && (
                                <div className="absolute top-4 right-4 z-20">
                                    {isRecording ? (
                                        <div className="flex items-center bg-red-600/90 backdrop-blur text-white px-3 py-1.5 rounded-full text-xs font-bold animate-pulse shadow-lg">
                                            <div className="w-2 h-2 bg-white rounded-full mr-2"></div>REC {timeLeft}s
                                        </div>
                                    ) : (
                                        <div className="flex items-center bg-black/50 backdrop-blur text-white px-3 py-1.5 rounded-full text-xs font-medium border border-white/20">
                                            <div className="w-2 h-2 bg-green-500 rounded-full mr-2"></div>Camera Active
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>
                    )}

                    {/* Spinner */}
                    {!stream && !selfiePreviewUrl && !recordedBlob && (
                        <div className="absolute inset-0 flex items-center justify-center bg-gray-900 text-white">
                             <svg className="animate-spin h-8 w-8 text-white" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
                        </div>
                    )}
                </div>

                {/* --- CONTROLS AREA --- */}

                {/* PHASE 1: SELFIE CONTROLS */}
                {stepPhase === 'selfie' && (
                    <div className="flex flex-col gap-3">
                        {!selfieBlob ? (
                            <button
                                onClick={handleTakeSelfie}
                                disabled={!stream}
                                className="w-full bg-professional-blue hover:bg-professional-blue-hover text-white font-semibold py-4 px-6 rounded-xl shadow-lg transition-all duration-300 flex items-center justify-center gap-2"
                            >
                                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 13a3 3 0 11-6 0 3 3 0 016 0z" /></svg>
                                Take Selfie
                            </button>
                        ) : (
                            <div className="flex gap-3">
                                <button onClick={handleRetakeSelfie} className="flex-1 bg-white border-2 border-gray-200 text-gray-700 font-semibold py-3 px-6 rounded-xl hover:bg-gray-50">
                                    Retake
                                </button>
                                <button onClick={handleConfirmSelfie} className="flex-1 bg-green-600 text-white font-semibold py-3 px-6 rounded-xl hover:bg-green-700 shadow-lg">
                                    Continue to Video &rarr;
                                </button>
                            </div>
                        )}
                    </div>
                )}

                {/* PHASE 2: VIDEO CONTROLS */}
                {stepPhase === 'video' && (
                    <>
                        <div className={`text-center p-4 rounded-xl border mb-6 transition-all duration-300 min-h-[5rem] flex items-center justify-center flex-col ${isRecording ? 'bg-blue-50 border-professional-blue shadow-lg scale-105' : 'bg-white border-gray-200'}`}>
                            <p className={`text-lg font-bold transition-all duration-300 ${isRecording ? 'text-professional-blue text-xl' : 'text-gray-700'}`}>
                                {actionPrompt}
                            </p>
                            {isRecording && <p className="text-xs text-blue-400 mt-1 font-medium">Keep face in frame</p>}
                        </div>

                        <div className="flex flex-col gap-3">
                            {!isRecording && !recordedBlob && (
                                <button
                                    onClick={startRecording}
                                    className="w-full bg-professional-blue hover:bg-professional-blue-hover text-white font-semibold py-4 px-6 rounded-xl shadow-lg transition-all duration-300 flex items-center justify-center gap-2"
                                >
                                    <div className="w-3 h-3 bg-red-500 rounded-full animate-pulse"></div>
                                    Start Video Verification
                                </button>
                            )}

                            {isRecording && (
                                <button disabled className="w-full bg-gray-100 text-gray-400 font-semibold py-4 px-6 rounded-xl border border-gray-200 cursor-not-allowed">
                                    Recording... Follow Instructions
                                </button>
                            )}

                            {recordedBlob && (
                                <button onClick={handleRetakeVideo} className="w-full bg-white border-2 border-gray-200 text-gray-700 font-semibold py-3 px-6 rounded-xl hover:bg-gray-50">
                                    Retake Video
                                </button>
                            )}
                        </div>
                    </>
                )}
            </div>

            <div className="flex items-center justify-between mt-10 pt-6 border-t border-gray-100">
                <button
                    onClick={handleBack}
                    className="text-gray-500 hover:text-gray-900 font-medium px-6 py-3 rounded-xl hover:bg-gray-50 transition-all duration-300"
                >
                    Back
                </button>

                {/* Only enable submit if we have BOTH Selfie and Video */}
                <button
                    onClick={handleSubmit}
                    disabled={!recordedBlob || !selfieBlob}
                    className={`font-semibold py-3 px-8 rounded-xl transition-all duration-300 transform shadow-lg flex items-center
                ${(!recordedBlob || !selfieBlob)
                            ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                            : 'bg-green-600 hover:bg-green-700 text-white hover:-translate-y-0.5'}`}
                >
                    Submit KYC
                    <svg className="w-5 h-5 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" />
                    </svg>
                </button>
            </div>

            <style>{`
            @keyframes scan-y {
                0%, 100% { transform: translateY(0); opacity: 0; }
                10% { opacity: 1; }
                50% { transform: translateY(320px); }
                90% { opacity: 1; }
            }
            .animate-scan-y {
                animation: scan-y 2s linear infinite;
            }
        `}</style>
        </div>
    );
};

export default Step3LivenessCheck;