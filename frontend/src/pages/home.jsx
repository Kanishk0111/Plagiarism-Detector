import React from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";

export default function Home() {
  return (
    <div className="min-h-screen flex flex-col bg-gradient-to-b from-blue-50 via-white to-gray-50 text-gray-800">
      {/* ===== HEADER ===== */}
      <header className="w-full bg-white shadow-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto flex justify-between items-center py-4 px-6">
          <Link
            to="/"
            className="text-2xl font-bold text-blue-600 hover:text-blue-700 transition"
          >
            Advanced Plagiarism Detector
          </Link>
          <nav className="space-x-6 text-gray-600 font-medium">
            <Link to="/" className="hover:text-blue-600">
              Home
            </Link>
            <Link to="/upload" className="hover:text-blue-600">
              Upload
            </Link>
            <Link to="/analysis" className="hover:text-blue-600">
              Analysis
            </Link>
            <Link to="/about" className="hover:text-blue-600">
              About
            </Link>
            <Link
              to="/login"
              className="border border-blue-600 px-4 py-1 rounded-lg text-blue-600 hover:bg-blue-600 hover:text-white transition"
            >
              Login
            </Link>
          </nav>
        </div>
      </header>

      {/* ===== HERO SECTION ===== */}
      <main className="flex-1 flex flex-col items-center justify-center text-center px-6 mt-16">
        <motion.h1
          initial={{ opacity: 0, y: -30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          className="text-5xl sm:text-6xl font-extrabold mb-6 leading-tight"
        >
          AI-Powered{" "}
          <span className="text-blue-600">Plagiarism Detection System</span>
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3, duration: 0.8 }}
          className="text-lg text-gray-600 max-w-2xl mb-10"
        >
          Detect plagiarism with precision using semantic and contextual
          similarity analysis. Upload your documents and get detailed reports
          instantly.
        </motion.p>

        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.6, duration: 0.7 }}
          className="flex gap-4 flex-wrap justify-center"
        >
          <Link
            to="/upload"
            className="bg-blue-600 text-white px-8 py-3 rounded-lg shadow-md hover:bg-blue-700 transition-transform transform hover:scale-105"
          >
            Get Started
          </Link>
          <Link
            to="/analysis"
            className="border border-blue-600 text-blue-600 px-8 py-3 rounded-lg hover:bg-blue-50 transition-transform transform hover:scale-105"
          >
            View Analysis
          </Link>
        </motion.div>

        {/* ===== FEATURE CARDS ===== */}
        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          transition={{ delay: 0.4, duration: 1 }}
          className="mt-24 grid sm:grid-cols-2 lg:grid-cols-3 gap-8 max-w-6xl"
        >
          <FeatureCard
            title="Deep Text Comparison"
            desc="Our algorithm goes beyond keyword matching — it analyzes context, meaning, and sentence structure for accurate results."
            icon="🔍"
          />
          <FeatureCard
            title="Batch Document Analysis"
            desc="Upload multiple documents simultaneously and compare them across large datasets with optimized performance."
            icon="📂"
          />
          <FeatureCard
            title="Instant Reports"
            desc="Get real-time similarity scores, match highlights, and downloadable detailed plagiarism reports."
            icon="⚡"
          />
        </motion.div>
      </main>

      {/* ===== FOOTER ===== */}
      <footer className="bg-gray-100 mt-16 py-6 text-center text-sm text-gray-600">
        <p>© {new Date().getFullYear()} Advanced Plagiarism Detector</p>
        <p className="mt-1">Built with ❤️ using React, Django & AI</p>
      </footer>
    </div>
  );
}

/* ===== FEATURE CARD COMPONENT ===== */
function FeatureCard({ title, desc, icon }) {
  return (
    <motion.div
      whileHover={{ scale: 1.05 }}
      className="bg-white p-8 rounded-2xl shadow hover:shadow-lg transition duration-300 text-left"
    >
      <div className="text-4xl mb-4">{icon}</div>
      <h3 className="text-xl font-semibold mb-2 text-gray-800">{title}</h3>
      <p className="text-gray-600 text-sm">{desc}</p>
    </motion.div>
  );
}
