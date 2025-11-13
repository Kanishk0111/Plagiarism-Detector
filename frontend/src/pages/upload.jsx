import React, { useState } from "react";
import { motion } from "framer-motion";
import { Upload, FileText, Loader2, Layers } from "lucide-react";
import { useNavigate } from "react-router-dom";
import toast from "react-hot-toast";

export default function UploadPage() {
  const [mode, setMode] = useState("single");
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleFileChange = (e) => {
    const selected = Array.from(e.target.files || []);
    setFiles(selected);
  };

  const handleUpload = async () => {
    if (!files.length) {
      toast.error("Please select at least one file.");
      return;
    }

    setLoading(true);
    const token = localStorage.getItem("token");
    const formData = new FormData();

    files.forEach((file) => formData.append("files", file));

    try {
      if (mode === "single") {
        formData.delete("files");
        formData.append("file", files[0]);
        formData.append("auto_analyze", "true");

        const uploadRes = await fetch("http://127.0.0.1:8000/api/v1/documents/upload", {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
          body: formData,
        });

        const uploadData = await uploadRes.json();
        if (!uploadRes.ok) throw new Error(uploadData.detail || "Upload failed");

        const docId = uploadData.document?.id;

        const analysisRes = await fetch("http://127.0.0.1:8000/api/v1/analysis/", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ document_id: docId }),
        });

        const analysis = await analysisRes.json();
        if (!analysisRes.ok) throw new Error(analysis.detail || "Analysis failed");

        toast.success("Upload successful. Redirecting to analysis...");
        navigate(`/analysis/${analysis.id}`);
      } else {
        const uploadRes = await fetch("http://127.0.0.1:8000/api/v1/documents/upload-multiple", {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
          body: formData,
        });

        const uploadData = await uploadRes.json();
        if (!uploadRes.ok) throw new Error(uploadData.detail || "Upload failed");

        const docIds = uploadData.uploaded.map((d) => d.document_id);
        if (docIds.length < 2) throw new Error("Upload at least two valid files.");

        const compareRes = await fetch("http://127.0.0.1:8000/api/v1/analysis/internal", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ document_ids: docIds }),
        });

        const compareData = await compareRes.json();
        if (!compareRes.ok) throw new Error(compareData.detail || "Comparison failed");

        toast.success("Internal comparison started.");
        navigate(`/results/${compareData.batch_id}`);
      }
    } catch (err) {
      toast.error(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-blue-100 to-blue-200 px-6">
      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, ease: "easeOut" }}
        className="bg-white rounded-2xl shadow-xl w-full max-w-3xl p-10 border border-gray-100"
      >
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7 }}
          className="text-center mb-10"
        >
          <h1 className="text-4xl font-extrabold mb-4 text-gray-800">
            Advanced <span className="text-blue-600">Plagiarism Detection</span>
          </h1>
          <p className="text-gray-500 mt-2">
            Upload your document to check for plagiarism or compare multiple files.
          </p>
        </motion.div>

        {/* Mode Selector */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2, duration: 0.6 }}
          className="flex justify-center mb-8 space-x-4"
        >
          <button
            onClick={() => {
              setMode("single");
              setFiles([]);
            }}
            className={`px-6 py-2 rounded-md text-sm font-medium transition-all ${
              mode === "single"
                ? "bg-blue-600 text-white"
                : "bg-gray-100 text-gray-700 hover:bg-gray-200"
            }`}
          >
            Single File
          </button>
          <button
            onClick={() => {
              setMode("multiple");
              setFiles([]);
            }}
            className={`px-6 py-2 rounded-md text-sm font-medium transition-all ${
              mode === "multiple"
                ? "bg-blue-600 text-white"
                : "bg-gray-100 text-gray-700 hover:bg-gray-200"
            }`}
          >
            Multiple Files
          </button>
        </motion.div>

        {/* Upload Zone */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3, duration: 0.7 }}
          className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-blue-400 transition-colors bg-gray-50"
        >
          <div className="flex flex-col items-center space-y-3">
            {mode === "single" ? (
              <FileText className="text-blue-500" size={44} />
            ) : (
              <Layers className="text-blue-500" size={44} />
            )}

            <p className="text-gray-700 font-medium">
              {mode === "single"
                ? "Upload a file to analyze against global sources"
                : "Upload 2 or more files for internal comparison"}
            </p>

            {/* Light Blue Choose File Button */}
            <motion.label
              whileHover={{ scale: 1.05 }}
              htmlFor="file-upload"
              className="mt-3 inline-flex items-center px-6 py-2 bg-blue-100 text-blue-700 rounded-lg cursor-pointer hover:bg-blue-200 transition font-medium border border-blue-200"
            >
              <Upload size={18} className="mr-2" />
              {mode === "single" ? "Choose File" : "Choose Files"}
            </motion.label>

            <input
              key={`${mode}-${Date.now()}`}
              type="file"
              id="file-upload"
              name="files"
              multiple={mode === "multiple"}
              accept=".pdf,.doc,.docx,.txt"
              onChange={handleFileChange}
              className="hidden"
            />

            {/* File Summary */}
            {files.length > 0 && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.2 }}
                className="mt-4 w-full text-left text-gray-700"
              >
                <p className="text-sm font-medium mb-2">
                  📄 {files.length} {files.length === 1 ? "file selected" : "files selected"}
                </p>

                <ul className="text-sm text-gray-600 bg-gray-100 rounded-lg p-3 max-h-40 overflow-auto w-full">
                  {files.map((file, idx) => (
                    <li key={idx} className="truncate border-b last:border-0 py-1">
                      {file.name}
                    </li>
                  ))}
                </ul>
              </motion.div>
            )}
          </div>
        </motion.div>

        {/* Upload Button */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4, duration: 0.6 }}
          className="flex justify-center mt-10"
        >
          <motion.button
            whileHover={{ scale: 1.05 }}
            onClick={handleUpload}
            disabled={loading}
            className={`px-8 py-3 flex items-center justify-center rounded-lg font-medium text-white transition-all ${
              loading
                ? "bg-gray-400 cursor-not-allowed"
                : "bg-blue-600 hover:bg-blue-700 shadow-sm"
            }`}
          >
            {loading ? (
              <>
                <Loader2 className="animate-spin mr-2" size={18} /> Uploading...
              </>
            ) : (
              <>
                <Upload size={18} className="mr-2" />{" "}
                {mode === "single" ? "Start Analysis" : "Start Comparison"}
              </>
            )}
          </motion.button>
        </motion.div>
      </motion.div>
    </div>
  );
}
