import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { motion } from "framer-motion";
import toast from "react-hot-toast";

export default function Results() {
  // ✅ Get analysisId from the route
  const { analysisId } = useParams();
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  console.log("🧠 Route param received:", analysisId);

  useEffect(() => {
    if (!analysisId) {
      setError("No analysis ID found in route!");
      setLoading(false);
      return;
    }

    const fetchAnalysis = async () => {
      try {
        console.log(`📡 Fetching analysis ${analysisId}...`);
        const res = await fetch(`http://127.0.0.1:8000/api/v1/analysis/${analysisId}`);

        if (!res.ok) {
          throw new Error(`Failed to fetch analysis (status ${res.status})`);
        }

        const data = await res.json();
        console.log("✅ Analysis fetched:", data);

        setAnalysis(data);
      } catch (err) {
        console.error("❌ Error fetching analysis:", err);
        setError("Failed to fetch analysis results. Please check backend or ID.");
        toast.error("Failed to load analysis data.");
      } finally {
        setLoading(false);
      }
    };

    fetchAnalysis();
  }, [analysisId]);

  // ⏳ Loading UI
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-gray-600">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-center"
        >
          <p className="text-lg font-medium mb-2">Loading analysis results...</p>
          <div className="w-10 h-10 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto"></div>
        </motion.div>
      </div>
    );
  }

  // ⚠️ Error state
  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center text-red-600 font-semibold">
        <p>{error}</p>
      </div>
    );
  }

  // ✅ Success state
  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 to-blue-100 flex flex-col items-center justify-center px-6">
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="bg-white shadow-xl rounded-2xl p-10 max-w-3xl w-full"
      >
        <h1 className="text-3xl font-bold text-blue-600 mb-6 text-center">
          Plagiarism Analysis Report
        </h1>

        <div className="grid grid-cols-2 gap-4 text-gray-700">
          <div>
            <p><strong>ID:</strong> {analysis.id}</p>
            <p><strong>Status:</strong> {analysis.status}</p>
            <p><strong>Similarity:</strong> {analysis.overall_similarity_score?.toFixed(2)}%</p>
          </div>
          <div>
            <p><strong>Risk Level:</strong> {analysis.risk_level || "Pending"}</p>
            <p><strong>Matches:</strong> {analysis.matches_count}</p>
            <p><strong>Created:</strong> {new Date(analysis.created_at).toLocaleString()}</p>
          </div>
        </div>

        <div className="mt-6 p-4 rounded-xl bg-gray-100 text-gray-800 text-sm">
          <p><strong>Processing Time:</strong> {analysis.processing_time || "Not completed yet"}</p>
          <p><strong>Flagged Documents:</strong> {analysis.flagged_documents}</p>
        </div>

        <div className="mt-8 text-center">
          <button
            onClick={() => window.location.reload()}
            className="px-6 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg shadow transition-all"
          >
            Refresh Results
          </button>
        </div>
      </motion.div>
    </div>
  );
}
