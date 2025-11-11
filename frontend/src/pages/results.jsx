import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { useParams } from "react-router-dom";
import { FileText, AlertTriangle, CheckCircle, Loader2, Download } from "lucide-react";
import toast from "react-hot-toast";
import jsPDF from "jspdf";
import "jspdf-autotable";

export default function Results() {
  const { analysis_id } = useParams();
  const [loading, setLoading] = useState(true);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchResult = async () => {
      try {
        const response = await fetch(`http://127.0.0.1:8000/api/v1/analysis/${analysis_id}`);
        if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);

        const data = await response.json();
        setResult(data);
        toast.success("Analysis results loaded successfully!");
      } catch (err) {
        console.error("Error fetching analysis result:", err);
        setError("Failed to fetch analysis results. Please check backend or ID.");
        toast.error("Failed to load analysis results. Please try again.");
      } finally {
        setLoading(false);
      }
    };

    fetchResult();
  }, [analysis_id]);

  // 🧾 Generate downloadable PDF report
  const handleDownloadPDF = () => {
    if (!result) return;
    const doc = new jsPDF();
    doc.setFontSize(18);
    doc.text("Plagiarism Detection Report", 14, 22);

    doc.setFontSize(12);
    doc.text(`Analysis ID: ${analysis_id}`, 14, 32);
    doc.text(`Similarity Score: ${result.similarity}%`, 14, 40);

    if (result.matched_sources && result.matched_sources.length > 0) {
      const tableData = result.matched_sources.map((s, i) => [
        i + 1,
        s.source || "Unknown Source",
        s.percent || "N/A",
        s.snippet || "",
      ]);

      doc.autoTable({
        startY: 50,
        head: [["#", "Source", "Match %", "Snippet"]],
        body: tableData,
      });
    }

    doc.save(`Plagiarism_Report_${analysis_id}.pdf`);
    toast.success("PDF report downloaded successfully! 📄");
  };

  // ⏳ Loading State
  if (loading) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5 }}
          className="bg-white/80 backdrop-blur-xl shadow-xl rounded-2xl p-10 text-center"
        >
          <Loader2 className="animate-spin text-blue-600 mx-auto mb-4" size={40} />
          <h2 className="text-2xl font-semibold text-blue-700 mb-2">
            Fetching Results...
          </h2>
          <p className="text-gray-500">Please wait while we load your report.</p>
        </motion.div>
      </div>
    );
  }

  // ❌ Error State
  if (error) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-red-50 text-red-700">
        <AlertTriangle size={48} className="mb-4" />
        <h2 className="text-2xl font-semibold mb-2">Error</h2>
        <p>{error}</p>
      </div>
    );
  }

  // ✅ Success State
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 px-6 py-10">
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="bg-white/80 backdrop-blur-xl shadow-2xl rounded-2xl p-10 w-full max-w-4xl mx-auto"
      >
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-3xl font-bold text-blue-700">
            Plagiarism Analysis Result
          </h1>
          <FileText className="text-blue-600" size={36} />
        </div>

        {/* Similarity Score */}
        <div className="mb-10 text-center">
          <h2 className="text-2xl font-semibold text-gray-800 mb-2">
            Similarity Score
          </h2>
          <motion.p
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ duration: 0.6 }}
            className={`text-6xl font-extrabold ${
              result.similarity >= 70
                ? "text-red-600"
                : result.similarity >= 40
                ? "text-yellow-500"
                : "text-green-600"
            }`}
          >
            {result.similarity}%
          </motion.p>
          <p className="text-gray-500 mt-2">
            Based on semantic and textual similarity detection
          </p>
        </div>

        {/* Divider */}
        <div className="border-t border-gray-300 my-8"></div>

        {/* Matched Sources */}
        <div className="mb-8">
          <h3 className="text-xl font-semibold text-blue-700 mb-4">
            Matched Sources
          </h3>
          {result.matched_sources && result.matched_sources.length > 0 ? (
            <ul className="space-y-3">
              {result.matched_sources.map((item, index) => (
                <motion.li
                  key={index}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.1 }}
                  className="bg-gray-50 p-4 rounded-lg shadow flex items-center justify-between"
                >
                  <div>
                    <p className="font-medium text-gray-800">
                      {item.source || "Unknown Source"}
                    </p>
                    {item.snippet && (
                      <p className="text-sm text-gray-500 mt-1 italic">
                        "{item.snippet}"
                      </p>
                    )}
                  </div>
                  <span
                    className={`px-3 py-1 rounded-full text-sm font-semibold ${
                      item.percent >= 40
                        ? "bg-red-100 text-red-700"
                        : "bg-green-100 text-green-700"
                    }`}
                  >
                    {item.percent}%
                  </span>
                </motion.li>
              ))}
            </ul>
          ) : (
            <p className="text-gray-500 italic">No significant matches found.</p>
          )}
        </div>

        {/* Divider */}
        <div className="border-t border-gray-300 my-8"></div>

        {/* Footer */}
        <div className="text-center">
          <CheckCircle className="mx-auto text-green-500 mb-2" size={40} />
          <p className="text-gray-600">
            Report generated successfully. (ID: {analysis_id})
          </p>

          {/* Download Button */}
          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={handleDownloadPDF}
            className="mt-6 inline-flex items-center bg-blue-600 text-white px-5 py-3 rounded-lg shadow hover:bg-blue-700 transition-all"
          >
            <Download size={20} className="mr-2" />
            Download Report (PDF)
          </motion.button>
        </div>
      </motion.div>
    </div>
  );
}
