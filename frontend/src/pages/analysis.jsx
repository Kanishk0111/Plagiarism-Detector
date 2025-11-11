import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Loader2, BrainCircuit, Search, FileText } from "lucide-react";
import { useNavigate } from "react-router-dom";

export default function Analysis() {
  const navigate = useNavigate();
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState("Initializing Analysis...");

  // Simulated steps (for now — replace later with real backend polling)
  const steps = [
    "Analyzing text patterns...",
    "Extracting linguistic features...",
    "Comparing against academic sources...",
    "Scanning online repositories...",
    "Finalizing similarity report...",
  ];

  useEffect(() => {
    let stepIndex = 0;
    const interval = setInterval(() => {
      setProgress((prev) => {
        const next = prev + 20;
        if (next >= 100) {
          clearInterval(interval);
          setTimeout(() => {
            navigate("/results/12345"); // Redirect to results after done
          }, 1200);
        }
        return next;
      });

      if (stepIndex < steps.length) {
        setStatus(steps[stepIndex]);
        stepIndex++;
      }
    }, 1200);

    return () => clearInterval(interval);
  }, [navigate]);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-br from-indigo-50 to-blue-100 px-6">
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="bg-white/80 backdrop-blur-xl shadow-xl rounded-2xl p-10 w-full max-w-lg text-center"
      >
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
          className="flex justify-center mb-6"
        >
          <BrainCircuit size={64} className="text-blue-600" />
        </motion.div>

        <h1 className="text-3xl font-bold text-blue-700 mb-2">
          Analyzing Document
        </h1>
        <p className="text-gray-600 mb-8">{status}</p>

        {/* Progress Bar */}
        <div className="w-full bg-gray-200 rounded-full h-4 overflow-hidden mb-6">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${progress}%` }}
            transition={{ duration: 0.8, ease: "easeInOut" }}
            className="h-full bg-blue-600"
          ></motion.div>
        </div>

        {/* Animated Loader */}
        <motion.div
          animate={{ rotate: 360 }}
          transition={{ repeat: Infinity, duration: 1.2, ease: "linear" }}
          className="flex justify-center"
        >
          <Loader2 size={32} className="text-blue-500" />
        </motion.div>

        {/* Step icons for fun */}
        <div className="mt-10 flex justify-center space-x-8 text-gray-400">
          <Search size={28} />
          <FileText size={28} />
          <BrainCircuit size={28} />
        </div>
      </motion.div>

      <footer className="mt-8 text-gray-500 text-sm">
        AI-Powered Plagiarism Detection in Progress...
      </footer>
    </div>
  );
}
