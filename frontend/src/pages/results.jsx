import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import toast from "react-hot-toast";

export default function Results() {
  const { analysisId } = useParams();
  const navigate = useNavigate();

  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Utility function: Get risk color based on similarity
  const getRiskLevel = (score) => {
    if (score < 20) return "low";
    if (score < 50) return "medium";
    return "high";
  };

  useEffect(() => {
    if (!analysisId) {
      setError("No analysis ID found.");
      setLoading(false);
      return;
    }

    const token = localStorage.getItem("token");
    if (!token) {
      toast.error("Please login first.");
      navigate("/login");
      return;
    }

    const load = async () => {
      try {
        const res = await fetch(
          `http://127.0.0.1:8000/api/v1/analysis/${analysisId}`,
          {
            headers: { Authorization: `Bearer ${token}` },
          }
        );

        if (!res.ok) throw new Error("Failed to fetch analysis.");

        const data = await res.json();
        setAnalysis(data);
      } catch (err) {
        console.error(err);
        setError("Could not load analysis.");
        toast.error("Error fetching data.");
      } finally {
        setLoading(false);
      }
    };

    load();
  }, [analysisId, navigate]);

  if (loading)
    return (
      <div className="min-h-screen flex items-center justify-center text-gray-700">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-center"
        >
          <p className="text-lg mb-3">Loading analysis...</p>
          <div className="w-10 h-10 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto"></div>
        </motion.div>
      </div>
    );

  if (error)
    return (
      <div className="min-h-screen flex items-center justify-center text-red-600 font-semibold">
        {error}
      </div>
    );

  const similarity = analysis?.overall_similarity_score || 0;
  const risk = getRiskLevel(similarity);

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-blue-100 flex items-center justify-center px-6 py-10">
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="bg-white shadow-xl rounded-2xl p-10 max-w-4xl w-full border border-gray-200"
      >
        {/* Header */}
        <h1 className="text-3xl font-bold text-blue-700 text-center mb-8">
          Plagiarism Analysis Report
        </h1>

        {/* Summary Section */}
        <div className="grid grid-cols-2 gap-6 text-gray-700 mb-6">
          <div>
            <p><strong>ID:</strong> {analysis?.id}</p>
            <p><strong>Status:</strong> {analysis?.status}</p>
            <p>
              <strong>Similarity:</strong>{" "}
              {similarity.toFixed(2)}%
            </p>
          </div>

          <div>
            <p><strong>Matches:</strong> {analysis?.matches_count}</p>
            <p>
              <strong>Risk Level:</strong>{" "}
              <span
                className={`px-3 py-1 rounded-lg text-white ${
                  risk === "low"
                    ? "bg-green-500"
                    : risk === "medium"
                    ? "bg-yellow-500"
                    : "bg-red-500"
                }`}
              >
                {risk.toUpperCase()}
              </span>
            </p>
            <p>
              <strong>Created:</strong>{" "}
              {new Date(analysis?.created_at).toLocaleString()}
            </p>
          </div>
        </div>

        {/* COLOR CODED SIMILARITY BAR */}
        <div className="mt-6">
          <p className="text-sm text-gray-600 mb-2">
            Overall Similarity Score
          </p>
          <div className="w-full h-4 bg-gray-200 rounded-full overflow-hidden">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${similarity}%` }}
              transition={{ duration: 1 }}
              className={`h-full ${
                risk === "low"
                  ? "bg-green-500"
                  : risk === "medium"
                  ? "bg-yellow-500"
                  : "bg-red-600"
              }`}
            ></motion.div>
          </div>
        </div>

        {/* FULL MATCH BREAKDOWN */}
        <div className="mt-10">
          <h2 className="text-2xl font-bold text-gray-800 mb-4">
            Match Breakdown
          </h2>

          {analysis?.matches?.length === 0 && (
            <p className="text-gray-600 italic">No matches found.</p>
          )}

          {analysis?.matches?.map((match, idx) => (
            <motion.div
              key={idx}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.1 }}
              className="p-4 bg-gray-100 rounded-xl mb-4 border border-gray-200"
            >
              <p><strong>Source:</strong> {match.source_title}</p>
              <p><strong>Similarity:</strong> {match.similarity.toFixed(2)}%</p>
              <p><strong>Type:</strong> {match.type}</p>

              <div className="mt-2 bg-white p-3 rounded-lg text-sm text-gray-800 border border-gray-300">
                <strong>Matched Text:</strong>
                <p className="mt-1 italic text-gray-700">
                  “{match.matched_text}”
                </p>
              </div>
            </motion.div>
          ))}
        </div>

        {/* Refresh Button */}
        <div className="mt-10 text-center">
          <motion.button
            whileHover={{ scale: 1.08 }}
            className="px-6 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg shadow-md transition-all"
            onClick={() => window.location.reload()}
          >
            Refresh Results
          </motion.button>
        </div>
      </motion.div>
    </div>
  );
}
