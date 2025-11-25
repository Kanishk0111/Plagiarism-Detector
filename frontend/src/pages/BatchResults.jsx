// frontend/src/pages/BatchResults.jsx
import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import axios from "axios";
import API_BASE_URL from "../config";
import { Loader2, FileSearch } from "lucide-react";
import toast from "react-hot-toast";

export default function BatchResults() {
  const { batchId } = useParams();

  const [loading, setLoading] = useState(true);
  const [results, setResults] = useState([]);
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState(null);

  // -------------------------------------------------------------
  // FETCH RESULTS
  // -------------------------------------------------------------
  const fetchResults = async () => {
  try {
    const token = localStorage.getItem("access_token");
    if (!token) {
        setError("Authentication expired. Please login again.");
        return;
    }

    const res = await axios.get(
      `${API_BASE_URL}/api/v1/batch/${batchId}/results`,
      { headers: { Authorization: `Bearer ${token}` } }
    );

    // Convert backend dict -> array
    const resultArray = Object.values(res.data.results || {});

    setResults(resultArray);
    setSummary(res.data.summary);

  } catch (err) {
    setError(err.response?.data?.detail || "Failed to load batch results.");
  } finally {
    setLoading(false);
  }
};


  useEffect(() => {
    fetchResults();
  }, [batchId]);

  // -------------------------------------------------------------
  // LOADING STATE
  // -------------------------------------------------------------
  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen">
        <Loader2 className="animate-spin text-blue-600" size={48} />
        <p className="text-gray-500 mt-4">Loading batch results…</p>
      </div>
    );
  }

  // -------------------------------------------------------------
  // ERROR STATE
  // -------------------------------------------------------------
  if (error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen">
        <FileSearch size={48} className="text-red-500" />
        <p className="text-red-600 mt-4">{error}</p>
      </div>
    );
  }

  // -------------------------------------------------------------
  // MAIN UI
  // -------------------------------------------------------------
  return (
    <div className="min-h-screen bg-gray-100 p-6">
      <div className="max-w-6xl mx-auto bg-white shadow-lg rounded-xl p-8">
        <h1 className="text-3xl font-bold mb-6 text-center">
          Batch Analysis Results
        </h1>

        {/* SUMMARY SECTION */}
        {summary && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-10">
            <SummaryCard
              title="Total Documents"
              value={summary.total_documents}
            />
            <SummaryCard
              title="Plagiarized"
              value={summary.plagiarized_count}
              color="text-red-600"
            />
            <SummaryCard
              title="Original"
              value={summary.original_count}
              color="text-green-600"
            />
            <SummaryCard
              title="Avg Similarity"
              value={`${summary.average_similarity.toFixed(2)}%`}
              color="text-blue-600"
            />
          </div>
        )}

        {/* RESULTS TABLE */}
        <div className="overflow-x-auto">
          <table className="w-full border-collapse border">
            <thead className="bg-blue-50">
              <tr>
                <th className="border p-3 text-left">Document</th>
                <th className="border p-3 text-left">Similarity</th>
                <th className="border p-3 text-left">Flagged Count</th>
                <th className="border p-3 text-left">Plagiarized</th>
                <th className="border p-3 text-left">Top Matches</th>
              </tr>
            </thead>

            <tbody>
              {results.map((r) => (
                <tr key={r.document_id} className="hover:bg-gray-50">
                  <td className="border p-3 font-medium">{r.document_title}</td>

                  <td className="border p-3">
                    <span
                      className={`font-semibold ${
                        r.overall_similarity >= 60
                          ? "text-red-600"
                          : "text-green-700"
                      }`}
                    >
                      {r.overall_similarity.toFixed(2)}%
                    </span>
                  </td>

                  <td className="border p-3 text-center">{r.flagged_count}</td>

                  <td className="border p-3">
                    {r.is_plagiarized ? (
                      <span className="text-red-600 font-semibold">
                        Yes
                      </span>
                    ) : (
                      <span className="text-green-600 font-semibold">
                        No
                      </span>
                    )}
                  </td>

                  {/* TOP MATCHES */}
                  <td className="border p-3">
                    {(() => {
                        // SAFEST unified fallback for *all* modes:
                        const topMatches = r.top_matches || r.matches || [];

                        if (topMatches.length === 0) {
                        return <span className="text-gray-400">No strong matches</span>;
                        }

                        return (
                        <ul className="list-disc ml-5 text-sm">
                            {topMatches.map((m, i) => (
                            <li key={i}>
                                <span className="font-semibold">
                                {m.corpus_title || m.document_title || "Document"}
                                </span>{" "}
                                — {m.similarity_score?.toFixed(2) || 0}%
                            </li>
                            ))}
                        </ul>
                        );
                    })()}
                    </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* BACK BUTTON */}
        <div className="text-center mt-8">
          <button
            className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg"
            onClick={() => window.history.back()}
          >
            Back
          </button>
        </div>
      </div>
    </div>
  );
}

// -------------------------------------------------------------
// SUMMARY CARD COMPONENT
// -------------------------------------------------------------
function SummaryCard({ title, value, color }) {
  return (
    <div className="bg-white shadow-md p-4 rounded-lg border">
      <p className="text-gray-500 text-sm">{title}</p>
      <h2 className={`text-2xl font-bold mt-1 ${color}`}>{value}</h2>
    </div>
  );
}
