// frontend/src/pages/analysis-list.jsx

import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { FileSearch, Loader2, AlertCircle } from "lucide-react";
import API_BASE_URL from "../config";

export default function AnalysisList() {
  const [batches, setBatches] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchBatches = async () => {
      try {
        const token = localStorage.getItem("access_token");

        const res = await fetch(`${API_BASE_URL}/api/v1/batch/list`, {
          headers: { Authorization: `Bearer ${token}` },
        });

        const data = await res.json();
        setBatches(data); 
      } catch (err) {
        console.error("Failed to load batches", err);
      } finally {
        setLoading(false);
      }
    };

    fetchBatches();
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
          Batch Analyses
        </h1>

        {loading ? (
          <div className="flex justify-center py-20">
            <Loader2 className="animate-spin text-blue-600" size={36} />
          </div>
        ) : batches.length === 0 ? (
          <div className="text-center py-20">
            <AlertCircle className="mx-auto text-gray-400" size={40} />
            <p className="text-gray-500 mt-2">No batch analyses found.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {batches.map((batch, idx) => (
              <motion.div
                key={batch.batch_id}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: idx * 0.05 }}
                className="border border-gray-200 bg-gray-50 rounded-xl p-5 hover:shadow-md transition"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-lg font-semibold text-gray-800">
                      Batch #{batch.batch_id}
                    </h2>
                    <p className="text-gray-600 text-sm">
                      Documents: {batch.total_documents}
                    </p>
                    <p className="text-gray-600 text-sm">
                      Status:{" "}
                      <span
                        className={
                          batch.status === "completed"
                            ? "text-green-600 font-medium"
                            : batch.status === "failed"
                            ? "text-red-600 font-medium"
                            : "text-blue-600 font-medium"
                        }
                      >
                        {batch.status}
                      </span>
                    </p>
                  </div>

                  <a
                    href={`/batch/${batch.batch_id}`}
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
