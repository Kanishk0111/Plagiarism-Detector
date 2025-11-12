import React, { useState } from "react";
import { motion } from "framer-motion";
import { CloudUpload, FileText, CheckCircle } from "lucide-react";
import { useNavigate } from "react-router-dom";
import toast from "react-hot-toast";

export default function Upload() {
  const [file, setFile] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploaded, setUploaded] = useState(false);
  const navigate = useNavigate();

  // 📂 Handle file selection
  const handleFile = (selectedFile) => {
    if (selectedFile) {
      setFile(selectedFile);
      setUploaded(false);
    }
  };

  // 🎯 Handle drag & drop behavior
  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") setDragActive(true);
    else if (e.type === "dragleave") setDragActive(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    const droppedFile = e.dataTransfer.files[0];
    handleFile(droppedFile);
  };

  // 🚀 Upload file + trigger analysis
  const handleUpload = async () => {
    if (!file) {
      toast.error("Please select a file before uploading!");
      return;
    }

    setUploading(true);
    console.log("🚀 Upload started for:", file.name);

    try {
      // Step 1️⃣: Upload document
      const formData = new FormData();
      formData.append("file", file);

      const uploadResponse = await fetch("http://127.0.0.1:8000/api/v1/documents/upload", {
        method: "POST",
        body: formData,
      });

      if (!uploadResponse.ok) {
        throw new Error(`Document upload failed: ${uploadResponse.status}`);
      }

      const uploadData = await uploadResponse.json();
      console.log("📤 Upload response:", uploadData);

      const documentId =
        uploadData.document_id ||
        uploadData.document?.id ||
        uploadData.id;

      if (!documentId) {
        throw new Error("Missing document ID in upload response.");
      }

      toast.success("✅ Document uploaded successfully!");

      // Step 2️⃣: Create analysis
      const analysisPayload = {
        source_document_id: Number(documentId),
        analysis_type: "document_to_corpus",
        threshold: 50.0,
      };

      console.log("📦 Sending analysis payload:", analysisPayload);

      const analysisResponse = await fetch("http://127.0.0.1:8000/api/v1/analysis/", {
        method: "POST",
        headers: {
          Accept: "application/json",
          "Content-Type": "application/json",
        },
        body: JSON.stringify(analysisPayload),
      });

      if (!analysisResponse.ok) {
        throw new Error(`Analysis creation failed: ${analysisResponse.status}`);
      }

      const analysisData = await analysisResponse.json();
      console.log("🧠 Analysis creation response:", analysisData);

      const analysisId = analysisData?.analysis?.id;
      console.log("🆔 Extracted Analysis ID:", analysisId);

      if (!analysisId) {
        toast.error("Missing analysis ID from backend response.");
        throw new Error("Invalid analysis response — missing ID.");
      }

      // 3️⃣ Confirm analysis ID exists and redirect
      toast.success("🧩 Analysis started successfully!");
      setUploaded(true);
      setUploading(false);

      // Safety delay to ensure data persistence
      setTimeout(() => {
        console.log(`🔗 Redirecting to /analysis/${analysisId}`);
        navigate(`/analysis/${analysisId}`, { replace: true });
      }, 1500);
    } catch (error) {
      console.error("❌ Upload or Analysis Error:", error);
      toast.error("Error uploading file or starting analysis. Check backend logs.");
      setUploading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 px-4">
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="bg-white/80 backdrop-blur-xl shadow-xl rounded-2xl p-10 w-full max-w-lg text-center"
      >
        <h1 className="text-3xl font-bold text-blue-600 mb-2">
          Upload Document
        </h1>
        <p className="text-gray-600 mb-8">
          Upload a document (.txt, .pdf, .docx) to analyze for plagiarism.
        </p>

        {/* 🌥 Drag & Drop Upload Area */}
        <div
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          className={`relative border-2 border-dashed rounded-xl p-10 transition-all ${
            dragActive
              ? "border-blue-400 bg-blue-50"
              : "border-gray-300 bg-gray-50/50"
          }`}
        >
          {!file ? (
            <div className="flex flex-col items-center justify-center text-gray-500">
              <CloudUpload size={48} className="text-blue-500 mb-3" />
              <p className="text-lg mb-2">Drag & drop your file here</p>
              <p className="text-sm">or</p>
              <label className="mt-3 px-5 py-2 bg-blue-600 text-white rounded-lg cursor-pointer hover:bg-blue-700 transition">
                Browse File
                <input
                  type="file"
                  accept=".txt,.pdf,.docx"
                  onChange={(e) => handleFile(e.target.files[0])}
                  className="hidden"
                />
              </label>
            </div>
          ) : (
            <div className="flex flex-col items-center text-gray-700">
              <FileText size={42} className="text-blue-500 mb-3" />
              <p className="font-medium">{file.name}</p>
              <p className="text-sm text-gray-500 mt-1">
                {(file.size / 1024).toFixed(1)} KB
              </p>
              <button
                onClick={() => setFile(null)}
                className="mt-4 text-red-500 text-sm hover:underline"
              >
                Remove file
              </button>
            </div>
          )}
        </div>

        {/* 🔘 Upload Button */}
        <div className="mt-8">
          <motion.button
            whileHover={{ scale: 1.03 }}
            whileTap={{ scale: 0.97 }}
            onClick={handleUpload}
            disabled={uploading}
            className={`w-full py-3 rounded-lg font-semibold shadow ${
              uploading
                ? "bg-gray-400 cursor-not-allowed"
                : "bg-blue-600 hover:bg-blue-700 text-white"
            } transition-all`}
          >
            {uploading ? "Uploading..." : "Upload & Analyze"}
          </motion.button>

          {/* ✅ Upload Success Message */}
          {uploaded && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5 }}
              className="flex items-center justify-center mt-6 text-green-600"
            >
              <CheckCircle className="mr-2" size={22} />
              <p>File uploaded successfully!</p>
            </motion.div>
          )}
        </div>
      </motion.div>
    </div>
  );
}
