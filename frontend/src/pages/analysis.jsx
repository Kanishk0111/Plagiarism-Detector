// frontend/src/pages/analysis.jsx

import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import axios from "axios";
import API_BASE_URL from "../config";
import { Loader2 } from "lucide-react";

export default function Analysis() {
  const { analysisId } = useParams();   // ✅ THE FIX
  const [loading, setLoading] = useState(true);
  const [analysis, setAnalysis] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!analysisId) {
      setError("Invalid analysis ID");
      setLoading(false);
      return;
    }

    const token = localStorage.getItem("access_token");

    axios
      .get(`${API_BASE_URL}/api/v1/analysis/${analysisId}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      .then((res) => {
        setAnalysis(res.data);
      })
      .catch((err) => {
        setError(err.response?.data?.detail || "Failed to fetch analysis");
      })
      .finally(() => setLoading(false));
  }, [analysisId]);

  // LOADING UI
  if (loading) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center">
        <Loader2 size={40} className="animate-spin text-blue-600" />
        <p className="mt-4 text-lg font-medium text-gray-700">
          Processing Analysis...
        </p>
      </div>
    );
  }

  // ERROR UI
  if (error) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center">
        <h1 className="text-3xl font-bold text-red-600 mb-3">Analysis Error</h1>
        <p className="text-gray-600 text-lg">{error}</p>
      </div>
    );
  }

  // SUCCESS UI
  return (
    <div className="p-10">
      <h1 className="text-3xl font-bold text-blue-700 mb-4">
        Analysis #{analysisId}
      </h1>

      <pre className="bg-gray-100 p-4 rounded-lg text-sm">
        {JSON.stringify(analysis, null, 2)}
      </pre>
    </div>
  );
}
