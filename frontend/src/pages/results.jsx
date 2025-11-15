import React, { useEffect, useState } from "react";
import axios from "axios";
import API_BASE_URL from "../config";
import { useParams } from "react-router-dom";

export default function ResultsPage() {
  const { id } = useParams();
  const [analysis, setAnalysis] = useState(null);
  const [matches, setMatches] = useState([]);
  const [stats, setStats] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadAnalysis = async () => {
      try {
        const token = localStorage.getItem("access_token");

        // ---- GET ANALYSIS DETAILS ----
        const res = await axios.get(
          `${API_BASE_URL}/api/v1/analysis/${id}`,
          {
            headers: { Authorization: `Bearer ${token}` }
          }
        );

        console.log("ANALYSIS RESPONSE:", res.data);

        // backend returns { analysis, matches, statistics }
        setAnalysis(res.data.analysis || null);
        setStats(res.data.statistics || {});

        // ---- GET MATCHES ----
        const res2 = await axios.get(
          `${API_BASE_URL}/api/v1/analysis/${id}/matches`,
          {
            headers: { Authorization: `Bearer ${token}` }
          }
        );

        setMatches(res2.data.matches || []);

      } catch (err) {
        console.error("LOAD ERROR → ", err);
      } finally {
        setLoading(false);
      }
    };

    loadAnalysis();
  }, [id]);

  if (loading) {
    return <div className="text-center mt-20">Loading results…</div>;
  }

  if (!analysis) {
    return (
      <div className="text-center mt-20 text-red-600 text-xl">
        Failed to load analysis.
      </div>
    );
  }

  return (
    <div className="p-10">
      <h1 className="text-3xl font-bold mb-4">Analysis Results</h1>

      <div className="mb-6 bg-white shadow p-5 rounded-lg">
        <p><strong>Status:</strong> {analysis.status}</p>
        <p><strong>Similarity Score:</strong> {analysis.overall_similarity_score}%</p>
        <p><strong>Risk Level:</strong> {analysis.risk_level}</p>
        <p><strong>Algorithm:</strong> {analysis.algorithm}</p>
      </div>

      <h2 className="text-xl font-semibold mt-6 mb-3">Matches</h2>

      {matches.length === 0 ? (
        <p>No matches found.</p>
      ) : (
        matches.map((m) => (
          <div key={m.id} className="bg-gray-100 p-4 my-3 rounded">
            <p><strong>Score:</strong> {m.match_percentage}%</p>
            <p><strong>Source Snippet:</strong> {m.source_snippet}</p>
            <p><strong>Matched Snippet:</strong> {m.match_snippet}</p>
          </div>
        ))
      )}

    </div>
  );
}
