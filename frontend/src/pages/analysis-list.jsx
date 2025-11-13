import React, { useEffect, useState } from "react";
import axios from "axios";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { FileSearch, Loader2 } from "lucide-react";
import toast from "react-hot-toast";

export default function AnalysisList() {
  const [analyses, setAnalyses] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchAnalyses = async () => {
      try {
        const token = localStorage.getItem("token");
        const response = await axios.get("http://127.0.0.1:8000/api/v1/analysis/", {
          headers: { Authorization: `Bearer ${token}` },
        });
        setAnalyses(response.data.analyses || []);
      } catch (error) {
        toast.error("Failed to fetch analyses.");
      } finally {
        setLoading(false);
      }
    };

    fetchAnalyses();
  }, []);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-blue-100 to-blue-200 px-6 py-12">
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="bg-white rounded-2xl shadow-xl w-full max-w-5xl p-10 border border-gray-100"
      >
        {/* Header */}
        <div className="text-center mb-10">
          <h1 className="text-4xl font-extrabold mb-4 text-gray-800">
            Your <span className="text-blue-600">Analysis Reports</span>
          </h1>
          <p className="text-gray-600">
            Review completed analyses or check their progress in real time.
          </p>
        </div>

        {/* Loading State */}
        {loading ? (
          <div className="flex flex-col items-center justify-center py-20 text-blue-600">
            <Loader2 className="animate-spin mb-4" size={36} />
            <p className="font-medium">Fetching your analyses...</p>
          </div>
        ) : analyses.length === 0 ? (
          <div className="text-center text-gray-600 py-20">
            <FileSearch className="mx-auto text-blue-400 mb-4" size={48} />
            <p>No analysis reports found yet.</p>
            <button
              onClick={() => navigate("/upload")}
              className="mt-6 bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-lg transition"
            >
              Start New Analysis
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm text-left border border-gray-200 rounded-lg overflow-hidden">
              <thead className="bg-blue-600 text-white">
                <tr>
                  <th className="px-6 py-3 font-semibold">#</th>
                  <th className="px-6 py-3 font-semibold">Document</th>
                  <th className="px-6 py-3 font-semibold">Status</th>
                  <th className="px-6 py-3 font-semibold">Average Score</th>
                  <th className="px-6 py-3 font-semibold">Created</th>
                  <th className="px-6 py-3 font-semibold text-center">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 bg-white">
                {analyses.map((analysis, index) => (
                  <tr
                    key={analysis.id}
                    className="hover:bg-blue-50 transition"
                  >
                    <td className="px-6 py-3 font-medium text-gray-700">
                      {index + 1}
                    </td>
                    <td className="px-6 py-3 text-gray-700">
                      {analysis.document_title || "Untitled"}
                    </td>
                    <td className="px-6 py-3">
                      <span
                        className={`px-3 py-1 rounded-full text-xs font-medium ${
                          analysis.status === "completed"
                            ? "bg-green-100 text-green-700"
                            : analysis.status === "failed"
                            ? "bg-red-100 text-red-700"
                            : "bg-yellow-100 text-yellow-700"
                        }`}
                      >
                        {analysis.status}
                      </span>
                    </td>
                    <td className="px-6 py-3 text-gray-700">
                      {analysis.avg_score
                        ? `${analysis.avg_score.toFixed(2)}%`
                        : "-"}
                    </td>
                    <td className="px-6 py-3 text-gray-500">
                      {new Date(analysis.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-3 text-center">
                      <button
                        onClick={() => navigate(`/results/${analysis.id}`)}
                        className="text-blue-600 hover:underline font-medium"
                      >
                        View Report
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </motion.div>
    </div>
  );
}
