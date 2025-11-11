import React, { useState } from "react";
import { motion } from "framer-motion";
import { CloudUpload, FileText, CheckCircle } from "lucide-react";

export default function Upload() {
  const [file, setFile] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploaded, setUploaded] = useState(false);

  const handleFile = (selectedFile) => {
    if (selectedFile) {
      setFile(selectedFile);
      setUploaded(false);
    }
  };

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

  const handleUpload = () => {
    if (!file) {
      alert("Please select a file first!");
      return;
    }

    setUploading(true);
    // Simulate upload delay
    setTimeout(() => {
      setUploading(false);
      setUploaded(true);
      console.log("Uploaded file:", file.name);
      // 🔗 TODO: integrate backend API call here later
    }, 2000);
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 px-4">
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="bg-white/80 backdrop-blur-xl shadow-xl rounded-2xl p-10 w-full max-w-lg text-center"
      >
        <h1 className="text-3xl font-bold text-blue-600 mb-2">Upload Document</h1>
        <p className="text-gray-600 mb-8">
          Upload a document (.txt, .pdf, .docx) to analyze for plagiarism.
        </p>

        {/* Drag & Drop Area */}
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

        {/* Upload Button */}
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

          {/* Upload Success Message */}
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
