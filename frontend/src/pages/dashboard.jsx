import React from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import FeatureCard from "../components/common/FeatureCard";
import { useNavigate } from "react-router-dom";
export default function Dashboard() {
  const token = localStorage.getItem("access_token");
  const navigate = useNavigate();
  return (
    <div className="min-h-screen flex flex-col bg-gradient-to-br from-blue-50 via-blue-100 to-blue-200 text-gray-800">
      {/* ===== HERO SECTION ===== */}
      <main className="flex-1 flex flex-col items-center justify-center text-center px-6 mt-16">
        <motion.h1
          initial={{ opacity: 0, y: -30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          className="text-5xl sm:text-6xl font-extrabold mb-6 leading-tight"
        >
          AI-Powered{" "}
          <span className="text-blue-700">Plagiarism Detection System</span>
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3, duration: 0.8 }}
          className="text-lg text-gray-700 max-w-2xl mb-10"
        >
          Detect plagiarism with precision using semantic and contextual
          similarity analysis. Upload your documents and get detailed reports
          instantly.
        </motion.p>

        {/* ===== CALL TO ACTION ===== */}
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.6, duration: 0.7 }}
          className="flex gap-4 flex-wrap justify-center"
        >
          {/* Dynamic Get Started Button */}
          {/*<Link
            to={token ? "/upload" : "/login"}
            className="bg-blue-600 text-white px-8 py-3 rounded-lg shadow-md hover:bg-blue-700 transition-transform transform hover:scale-105"
          >
            Get Started
          </Link>*/}

          {/* Only show 'View Analysis' if logged in */}
          
            <Link
              to="/analysis"
              //className="border border-blue-600 text-blue-600 px-8 py-3 rounded-lg hover:bg-blue-50 transition-transform transform hover:scale-105"
              className="bg-blue-600 text-white px-8 py-3 rounded-lg shadow-md hover:bg-blue-700 transition-transform transform hover:scale-105"
            >
              View Analysis List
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
            onClick={() => navigate("/project-submissions")}
          />
          <FeatureCard
            title="Instant Reports"
            desc="Get real-time similarity scores, match highlights, and downloadable detailed plagiarism reports."
            icon="⚡"
          />
        </motion.div>
      </main>

      {/* ===== FOOTER ===== */}
      <footer className="bg-white/60 backdrop-blur-sm mt-16 py-6 text-center text-sm text-gray-700 border-t border-gray-200">
        <p>© {new Date().getFullYear()} Advanced Plagiarism Detector</p>
        <p className="mt-1 text-gray-500">Built with ❤️ using React, Django & AI</p>
      </footer>
    </div>
  );
}

/* ===== FEATURE CARD COMPONENT ===== 
function FeatureCard({ title, desc, icon }) {
  return (
    <motion.div
      whileHover={{ scale: 1.05 }}
      className="bg-white/80 backdrop-blur-md p-8 rounded-2xl shadow hover:shadow-lg transition duration-300 text-left border border-gray-100"
    >
      <div className="text-4xl mb-4">{icon}</div>
      <h3 className="text-xl font-semibold mb-2 text-gray-800">{title}</h3>
      <p className="text-gray-600 text-sm">{desc}</p>
    </motion.div>
  );
}*/
