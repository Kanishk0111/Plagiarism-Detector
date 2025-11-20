import React, { useState } from "react";
import { motion } from "framer-motion";
import { Upload, FileText, Layers, Loader2 } from "lucide-react";
import axios from "axios";
import API_BASE_URL from "../config";
import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";

export default function UploadPage() {
  const [mode, setMode] = useState("single");
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  // -------------------------------------------------------------
  // WAIT UNTIL DOCUMENT STATUS = "completed"
  // -------------------------------------------------------------
  const waitForDocumentProcessing = async (documentId, token) => {
    return new Promise((resolve, reject) => {
      let attempts = 0;

      const interval = setInterval(async () => {
        attempts++;

        try {
          const res = await axios.get(
            `${API_BASE_URL}/api/v1/documents/${documentId}`,
            { headers: { Authorization: `Bearer ${token}` } }
          );

          if (res.data.status === "completed") {
            clearInterval(interval);
            resolve();
          }

          if (res.data.status === "failed") {
            clearInterval(interval);
            reject("Document processing failed");
          }

          if (attempts > 40) {
            clearInterval(interval);
            reject("Processing timeout");
          }
        } catch (err) {
          clearInterval(interval);
          reject(err);
        }
      }, 2000);
    });
  };

  // -------------------------------------------------------------
  // UPLOAD SINGLE DOCUMENT
  // -------------------------------------------------------------
  const uploadSingle = async (file) => {
    const token = localStorage.getItem("access_token");
    const form = new FormData();
    form.append("file", file);

    const res = await axios.post(
      `${API_BASE_URL}/api/v1/documents/upload`,
      form,
      {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "multipart/form-data",
        },
      }
    );

    return res.data.document.id;
  };

  // -------------------------------------------------------------
  // CREATE ANALYSIS FOR SINGLE DOC (document vs corpus)
  // -------------------------------------------------------------
  const createAnalysis = async (documentId) => {
    const token = localStorage.getItem("access_token");

    const res = await axios.post(
      `${API_BASE_URL}/api/v1/analysis/`,
      {
        source_document_id: documentId,
        use_corpus: true,
        algorithm: "tfidf_cosine",
        threshold: 50,
      },
      { headers: { Authorization: `Bearer ${token}` } }
    );

    return res.data.id;
  };

  // -------------------------------------------------------------
  // UPLOAD MULTIPLE DOCS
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

    // backend returns { uploaded: [{ document_id, ... }], document_ids: [...] }
    return res.data.document_ids ?? res.data.uploaded.map((d) => d.document_id);
  };

  // -------------------------------------------------------------
  // START PAIRWISE BATCH ANALYSIS (NEW)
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
  // WAIT FOR BATCH COMPLETION (NEW)
  // -------------------------------------------------------------
  const waitForBatchCompletion = async (batchId, token) => {
    return new Promise((resolve, reject) => {
      let attempts = 0;

      const interval = setInterval(async () => {
        attempts++;

        try {
          const res = await axios.get(
            `${API_BASE_URL}/api/v1/batch/${batchId}/status`,
            { headers: { Authorization: `Bearer ${token}` } }
          );

          if (res.data.status === "completed") {
            clearInterval(interval);
            resolve();
          }

          if (res.data.status === "failed") {
            clearInterval(interval);
            reject("Batch analysis failed");
          }

          if (attempts > 60) {
            clearInterval(interval);
            reject("Batch timeout");
          }
        } catch (err) {
          clearInterval(interval);
          reject(err);
        }
      }, 2000);
    });
  };

  // (Optional) Old createMultiAnalysis now unused – safe to delete if you want
  // const createMultiAnalysis = async (docIds) => { ... }

  // -------------------------------------------------------------
  // UPLOAD HANDLER
  // -------------------------------------------------------------
  const handleUpload = async () => {
    if (files.length === 0) {
      toast.error("Choose a file first.");
      return;
    }

    try {
      setLoading(true);
      const token = localStorage.getItem("access_token");

      // ---------------- SINGLE UPLOAD ----------------
      if (mode === "single") {
        toast.loading("Uploading file…");
        const docId = await uploadSingle(files[0]);

        toast.dismiss();
        toast.loading("Processing document…");

        await waitForDocumentProcessing(docId, token);

        toast.dismiss();
        toast.success("Document processed! Starting analysis…");

        const analysisId = await createAnalysis(docId);
        if (!analysisId) {
          toast.error("Analysis creation failed.");
          return;
        }

        navigate(`/results/${analysisId}`);
      }

      // ---------------- MULTIPLE UPLOAD (PAIRWISE) ----------------
      if (mode === "multiple") {
        if (files.length < 2) {
          toast.error("Upload at least 2 files.");
          return;
        }

        toast.loading("Uploading files…");
        const docIds = await uploadMultiple(files);

        toast.dismiss();
        toast.loading("Processing all documents…");

        // Wait for all docs to finish processing
        for (const id of docIds) {
          await waitForDocumentProcessing(id, token);
        }

        toast.dismiss();
        toast.loading("All documents processed! Running pairwise analysis…");

        // Start pairwise batch analysis
        const batchId = await startBatchAnalysis(docIds);

        // Wait until batch finishes
        await waitForBatchCompletion(batchId, token);

        toast.dismiss();
        toast.success("Pairwise analysis complete!");

        // TODO: change this route to whatever your batch results page is
        navigate(`/batch/${batchId}`);
      }
    } catch (err) {
      toast.dismiss();
      toast.error(err?.response?.data?.detail || "Processing failed.");
      console.error("UPLOAD/ANALYSIS ERROR → ", err);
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
          Upload single or multiple documents for plagiarism detection.
        </p>

        {/* MODE SWITCH */}
        <div className="flex justify-center gap-4 mb-8">
          <button
            className={`px-6 py-2 rounded-md ${
              mode === "single"
                ? "bg-blue-600 text-white"
                : "bg-gray-200 text-gray-600"
            }`}
            onClick={() => {
              setMode("single");
              setFiles([]);
            }}
          >
            Single Upload
          </button>

          <button
            className={`px-6 py-2 rounded-md ${
              mode === "multiple"
                ? "bg-blue-600 text-white"
                : "bg-gray-200 text-gray-600"
            }`}
            onClick={() => {
              setMode("multiple");
              setFiles([]);
            }}
          >
            Multiple Upload
          </button>
        </div>

        {/* UPLOAD BOX */}
        <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center bg-gray-50">
          {mode === "single" ? (
            <FileText size={42} className="text-blue-500 mx-auto mb-3" />
          ) : (
            <Layers size={42} className="text-blue-500 mx-auto mb-3" />
          )}

          <label
            htmlFor="file-input"
            className="cursor-pointer px-6 py-2 bg-blue-100 text-blue-700 rounded-lg inline-flex items-center"
          >
            <Upload size={18} className="mr-2" />
            {mode === "single" ? "Choose File" : "Choose Files"}
          </label>

          <input
            id="file-input"
            type="file"
            multiple={mode === "multiple"}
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

        {/* SUBMIT BUTTON */}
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
                <Loader2 className="animate-spin mr-2" size={18} /> Processing…
              </>
            ) : (
              <>
                <Upload size={18} className="mr-2" />
                {mode === "single" ? "Start Analysis" : "Upload & Compare"}
              </>
            )}
          </button>
        </div>
      </motion.div>
    </div>
  );
}
