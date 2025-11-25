import React, { useState } from "react";
import { motion } from "framer-motion";
import { Upload, Layers, Loader2 } from "lucide-react";
import axios from "axios";
import API_BASE_URL from "../config";
import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";

export default function UploadPage() {
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  // -------------------------------------------------------------
  // UPLOAD MULTIPLE DOCUMENTS
  // -------------------------------------------------------------
  const uploadMultiple = async (files) => {
    const token = localStorage.getItem("access_token");

    const form = new FormData();
    files.forEach((f) => form.append("files", f));

    const res = await axios.post(
      `${API_BASE_URL}/api/v1/documents/upload-multiple`,
      form,
      {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "multipart/form-data",
        },
      }
    );

    return (
      res.data.document_ids ??
      (res.data.uploaded || []).map((d) => d.document_id)
    );
  };

  // -------------------------------------------------------------
  // WAIT UNTIL ALL DOCUMENTS FINISH PROCESSING
  // -------------------------------------------------------------
  const waitUntilAllProcessed = async (documentIds) => {
    const token = localStorage.getItem("access_token");

    while (true) {
      await new Promise((resolve) => setTimeout(resolve, 2000)); // wait 2 sec

      const statuses = await Promise.all(
        documentIds.map(async (id) => {
          try {
            const res = await axios.get(
              `${API_BASE_URL}/api/v1/documents/${id}`,
              { headers: { Authorization: `Bearer ${token}` } }
            );
            return res.data.status;
          } catch {
            return "failed";
          }
        })
      );

      console.log("Document statuses:", statuses);

      // Still processing?
      const stillProcessing = statuses.some(
        (s) => s === "pending" || s === "processing"
      );

      if (!stillProcessing) {
        return;
      }
    }
  };

  // -------------------------------------------------------------
  // START BATCH ANALYSIS
  // -------------------------------------------------------------
  const startBatchAnalysis = async (documentIds) => {
    const token = localStorage.getItem("access_token");

    const res = await axios.post(
      `${API_BASE_URL}/api/v1/batch`,
      {
        document_ids: documentIds,
        algorithm: "tfidf_cosine",
        threshold: 50,
        ngram_size: 3,
        max_workers: 4,
        save_results: true,
      },
      {
        headers: { Authorization: `Bearer ${token}` },
      }
    );

    return res.data.batch_id;
  };

  // -------------------------------------------------------------
  // WAIT FOR BATCH COMPLETION
  // -------------------------------------------------------------
  const waitForBatchCompletion = async (batchId) => {
    const token = localStorage.getItem("access_token");

    while (true) {
      await new Promise((r) => setTimeout(r, 1500));

      const res = await axios.get(
        `${API_BASE_URL}/api/v1/batch/${batchId}/status`,
        { headers: { Authorization: `Bearer ${token}` } }
      );

      console.log("Batch status:", res.data.status);

      if (res.data.status === "completed") return;
      if (res.data.status === "failed")
        throw new Error("Batch analysis failed");
    }
  };

  // -------------------------------------------------------------
  // MAIN UPLOAD HANDLER
  // -------------------------------------------------------------
  const handleUpload = async () => {
    if (files.length < 2) {
      toast.error("Upload at least 2 files!");
      return;
    }

    try {
      setLoading(true);

      toast.loading("Uploading files…");
      const docIds = await uploadMultiple(files);

      toast.dismiss();
      toast.loading("Processing documents…");

      // Wait for ALL docs to finish processing
      await waitUntilAllProcessed(docIds);

      toast.dismiss();
      toast.loading("Starting batch analysis…");

      const batchId = await startBatchAnalysis(docIds);

      toast.dismiss();
      toast.loading("Running batch analysis…");

      await waitForBatchCompletion(batchId);

      toast.dismiss();
      toast.success("Batch analysis complete!");

      navigate(`/batch/${batchId}`);
    } catch (err) {
      toast.dismiss();
      console.error(err);

      toast.error(
        err?.response?.data?.detail ||
          err?.message ||
          "Upload/Batch failed"
      );
    } finally {
      setLoading(false);
    }
  };

  // -------------------------------------------------------------
  // UI
  // -------------------------------------------------------------
  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-blue-100 to-blue-200 px-6">
      <motion.div
        initial={{ opacity: 0, y: 25 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="bg-white rounded-2xl shadow-xl w-full max-w-3xl p-10"
      >
        <h1 className="text-4xl font-extrabold text-center mb-2">
          Upload <span className="text-blue-600">Documents</span>
        </h1>
        <p className="text-center text-gray-500 mb-8">
          Upload multiple documents for pairwise batch comparison.
        </p>

        {/* UPLOAD BOX */}
        <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center bg-gray-50">
          <Layers size={42} className="text-blue-500 mx-auto mb-3" />

          <label
            htmlFor="file-input"
            className="cursor-pointer px-6 py-2 bg-blue-100 text-blue-700 rounded-lg inline-flex items-center"
          >
            <Upload size={18} className="mr-2" />
            Choose Files
          </label>

          <input
            id="file-input"
            type="file"
            multiple
            accept=".pdf,.txt,.doc,.docx,.rtf"
            className="hidden"
            onChange={(e) => setFiles(Array.from(e.target.files))}
          />

          {files.length > 0 && (
            <div className="mt-4 bg-gray-100 border p-3 rounded-lg text-sm max-h-40 overflow-y-auto">
              {files.map((f, i) => (
                <div key={i} className="flex justify-between py-1 border-b">
                  <span>{f.name}</span>
                  <span className="text-gray-500">
                    {(f.size / 1024).toFixed(1)} KB
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="text-center mt-8">
          <button
            disabled={loading}
            onClick={handleUpload}
            className={`px-8 py-3 text-white rounded-lg ${
              loading ? "bg-gray-400" : "bg-blue-600 hover:bg-blue-700"
            } flex items-center mx-auto`}
          >
            {loading ? (
              <>
                <Loader2 className="animate-spin mr-2" size={18} />
                Processing…
              </>
            ) : (
              <>
                <Upload size={18} className="mr-2" />
                Upload & Compare
              </>
            )}
          </button>
        </div>
      </motion.div>
    </div>
  );
}
