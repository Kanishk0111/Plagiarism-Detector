// frontend/src/pages/ProjectSubmissionStatus.jsx

import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import axios from "axios";
import API_BASE_URL from "../config";

export default function ProjectSubmissionStatus() {
  const { batchId } = useParams();
  const [statusData, setStatusData] = useState(null);
  const [loading, setLoading] = useState(true);

  const token = localStorage.getItem("access_token");

  useEffect(() => {
    if (!batchId) return;

    const fetchStatus = async () => {
      try {
        const res = await axios.get(
          `${API_BASE_URL}/api/v1/submissions/${batchId}/status`,
          {
            headers: { Authorization: `Bearer ${token}` },
          }
        );

        setStatusData(res.data);
        setLoading(false);
      } catch (err) {
        console.error("Status fetch error:", err);
        setLoading(false);
      }
    };

    fetchStatus(); // initial fetch
    const interval = setInterval(fetchStatus, 2000);
    return () => clearInterval(interval);
  }, [batchId, token]);

  if (loading)
    return (
      <div className="text-center text-gray-600 text-xl mt-20">
        Loading batch status...
      </div>
    );

  if (!statusData)
    return (
      <div className="text-center text-red-600 mt-20 text-xl">
        Failed to load batch information.
      </div>
    );

  return (
    <div className="max-w-4xl mx-auto bg-white shadow-lg rounded-lg p-8 mt-8">
      <h1 className="text-3xl font-bold text-blue-700 mb-4">
        Batch Processing Status
      </h1>

      <p className="text-gray-600 mb-6">
        <strong>Batch ID:</strong> {batchId}
      </p>

      <div className="mb-6">
        <p className="text-lg font-semibold text-gray-800">
          Status:{" "}
          <span
            className={
              statusData.status === "completed"
                ? "text-green-600"
                : statusData.status === "failed"
                ? "text-red-600"
                : "text-blue-600"
            }
          >
            {statusData.status.toUpperCase()}
          </span>
        </p>

        <p className="text-gray-700 mt-2">
          Progress: {statusData.completed_documents} /{" "}
          {statusData.total_documents}
        </p>

        <div className="w-full bg-gray-200 h-3 rounded mt-2">
          <div
            className="bg-blue-600 h-3 rounded"
            style={{ width: `${statusData.progress}%` }}
          ></div>
        </div>
      </div>

      {/* COMPLETED STATE */}
      {statusData.status === "completed" && (
        <>
          <h2 className="text-2xl font-semibold text-gray-800 mt-8 mb-4">
            Analysis Results
          </h2>

          <div className="mt-8">
            <a
              className="bg-blue-600 text-white px-6 py-3 rounded-lg shadow hover:bg-blue-700 transition"
              href={`${API_BASE_URL}/api/v1/batch/${batchId}/results`}
              target="_blank"
              rel="noreferrer"
            >
              View Full JSON Report
            </a>
          </div>
        </>
      )}

      {statusData.status === "failed" && (
        <p className="mt-6 text-red-600">
          ❌ Error: {statusData.error || "Analysis failed"}
        </p>
      )}
    </div>
  );
}
