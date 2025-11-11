import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Loader2, BrainCircuit, Search, FileText, CheckCircle } from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";

export default function Analysis() {
  const navigate = useNavigate();
  const { analysis_id } = useParams();
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState("Initializing analysis engine...");
  const [completed, setCompleted] = useState(false);

  // Step-by-step messages for dynamic animation
  const steps = [
    "Analyzing text patterns...",
    "Extracting linguistic features...",
    "Comparing against academic sources...",
    "Scanning online repositories...",
    "Finalizing similarity report..."
  ];

  useEffect(() => {
    let stepIndex = 0;
    const interval = setInterval(() => {
      setProgress((prev) => {
        const next = prev + 20;
        if (next >= 100) {
          clearInterval(interval);
          setCompleted(true);
          setStatus("Analysis completed successfully ✅");

          // 👇 Add small delay before redirect to results page
          setTimeout(() => {
            navigate(`/results/${analysis_id}`);
          }, 1500);
        }
        return next;
      });

      if (stepIndex < steps.length) {
        setStatus(steps[stepIndex]);
        stepIndex++;
      }
    }, 1200);

    return () => clearInterval(interval);
  }, [navigate, analysis_id]);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-br from-blue-50 via-indigo-50 to-blue-100 px-6">
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="bg-white/80 backdrop-blur-xl shadow-2xl rounded-2xl p-10 w-full max-w-lg text-center border border-gray-100"
      >
        {/* Animated Header Icon */}
        <motion.div
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ delay: 0.3, duration: 0.5 }}
          className="flex justify-center mb-6"
        >
          {!completed ? (
            <BrainCircuit size={64} className="text-blue-600 drop-shadow-md" />
          ) : (
            <CheckCircle size={64} className="text-green-500 drop-shadow-md" />
          )}
        </motion.div>

        <h1 className="text-3xl font-bold text-blue-700 mb-3">
          {!completed ? "Analyzing Document" : "Analysis Complete"}
        </h1>

        <p
          className={`text-gray-600 mb-8 transition-all ${
            completed ? "text-green-600 font-medium" : ""
          }`}
        >
          {status}
        </p>

        {/* Progress Bar */}
        <div className="w-full bg-gray-200 rounded-full h-4 overflow-hidden mb-6">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${progress}%` }}
            transition={{ duration: 0.5, ease: "easeInOut" }}
            className={`h-full ${
              completed ? "bg-green-500" : "bg-blue-600"
            }`}
          ></motion.div>
        </div>

        {/* Animated Loader */}
        {!completed && (
          <motion.div
            animate={{ rotate: 360 }}
            transition={{ repeat: Infinity, duration: 1.2, ease: "linear" }}
            className="flex justify-center mb-3"
          >
            <Loader2 size={32} className="text-blue-500" />
          </motion.div>
        )}

        {/* Step Icons */}
        <div className="mt-8 flex justify-center space-x-8 text-gray-400">
          <Search size={28} />
          <FileText size={28} />
          <BrainCircuit size={28} />
        </div>

        {/* Analysis ID */}
        <p className="mt-8 text-sm text-gray-500">
          Report ID:{" "}
          <span className="font-semibold text-blue-700">{analysis_id}</span>
        </p>
      </motion.div>

      <footer className="mt-8 text-gray-500 text-sm">
        {completed
          ? "Analysis finished. Redirecting to results..."
          : "AI-Powered Plagiarism Detection in Progress..."}
      </footer>
    </div>
  );
}
