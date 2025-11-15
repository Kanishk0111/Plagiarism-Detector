import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { FileSearch, Loader2, AlertCircle } from "lucide-react";
import API_BASE_URL from "../config";

export default function AnalysisList() {
  const [analyses, setAnalyses] = useState([]);
  const [loading, setLoading] = useState(true);

  const token = localStorage.getItem("access_token");

  useEffect(() => {
    const fetchAnalyses = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/v1/analysis/`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        const data = await res.json();
        setAnalyses(data);
      } catch (err) {
        console.error("Failed to load analyses", err);
      } finally {
        setLoading(false);
      }
    };

    fetchAnalyses();
  }, []);

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-blue-100 to-blue-200 p-8">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="max-w-5xl mx-auto bg-white p-8 rounded-2xl shadow-xl"
      >
        <h1 className="text-3xl font-bold text-gray-800 mb-6 flex items-center gap-2">
          <FileSearch size={28} className="text-blue-600" />
          Your Analyses
        </h1>

        {loading ? (
          <div className="flex justify-center py-20">
            <Loader2 className="animate-spin text-blue-600" size={36} />
          </div>
        ) : analyses.length === 0 ? (
          <div className="text-center py-20">
            <AlertCircle className="mx-auto text-gray-400" size={40} />
            <p className="text-gray-500 mt-2">No analyses found.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {analyses.map((analysis, idx) => (
              <motion.div
                key={analysis.id}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: idx * 0.05 }}
                className="border border-gray-200 bg-gray-50 rounded-xl p-5 hover:shadow-md transition"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-lg font-semibold text-gray-800">
                      Analysis #{analysis.id}
                    </h2>
                    <p className="text-gray-600 text-sm">
                      Status:{" "}
                      <span
                        className={
                          analysis.status === "completed"
                            ? "text-green-600 font-medium"
                            : analysis.status === "failed"
                            ? "text-red-600 font-medium"
                            : "text-blue-600 font-medium"
                        }
                      >
                        {analysis.status}
                      </span>
                    </p>

                    {analysis.overall_similarity_score !== null && (
                      <p className="text-sm text-gray-600 mt-1">
                        Similarity Score:{" "}
                        <span className="font-semibold text-blue-700">
                          {analysis.overall_similarity_score.toFixed(2)}%
                        </span>
                      </p>
                    )}
                  </div>

                  <a
                    href={`/analysis/${analysis.id}`}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm"
                  >
                    View Details
                  </a>
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </motion.div>
    </div>
  );
}
