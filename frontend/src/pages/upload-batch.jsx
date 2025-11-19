// frontend/src/pages/upload-batch.jsx
import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { API_BASE_URL } from "../config"; // adjust path if your config is elsewhere

export default function UploadBatch() {
  const navigate = useNavigate();

  const [selectedFiles, setSelectedFiles] = useState([]); // File objects
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);
  const [info, setInfo] = useState(null);

  // validation constants
  const MAX_FILES = 70;
  const ALLOWED_EXTENSIONS = ["pdf", "docx"];

  function onFilesPicked(e) {
    setError(null);
    setInfo(null);
    const files = Array.from(e.target.files || []);

    // combine existing + new but enforce MAX_FILES
    const combined = [...selectedFiles, ...files].slice(0, MAX_FILES);

    // validate each file extension
    const invalid = combined.filter((f) => {
      const ext = f.name.split(".").pop().toLowerCase();
      return !ALLOWED_EXTENSIONS.includes(ext);
    });

    if (invalid.length > 0) {
      setError(
        `Only PDF and DOCX files are allowed. Invalid files: ${invalid
          .map((f) => f.name)
          .join(", ")}`
      );
      return;
    }

    setSelectedFiles(combined);
  }

  function removeFile(index) {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index));
  }

  async function onUpload() {
    setError(null);
    setInfo(null);

    if (selectedFiles.length === 0) {
      setError("Please select at least one file to upload.");
      return;
    }
    if (selectedFiles.length > MAX_FILES) {
      setError(`Maximum ${MAX_FILES} files allowed.`);
      return;
    }

    const token = localStorage.getItem("access_token");

    if (!token) {
      setError("Authentication token not found. Please login again.");
      return;
    }

    const form = new FormData();
    selectedFiles.forEach((file) => {
      // backend expects "files" field for each file
      form.append("files", file);
    });

    try {
      setUploading(true);

      const resp = await axios.post(
        `${API_BASE_URL}/api/v1/documents/upload-multiple`,
        form,
        {
          headers: {
            Authorization: `Bearer ${token}`,
            // note: axios will set the Content-Type multipart/form-data automatically with boundary
          },
          timeout: 5 * 60 * 1000, // 5 minutes - increase if needed for many large files
        }
      );

      // Expecting backend to return { batch_id: <id>, ... } as discussed
      const data = resp.data || {};

      // If backend returns batch_id, redirect to analysis page
      if (data.batch_id) {
        setInfo("Upload successful. Redirecting to analysis...");
        // small delay for user to see message then navigate
        setTimeout(() => {
          navigate(`/analysis/batch/${data.batch_id}`);
        }, 700);
      } else {
        // fallback: possibly backend returned uploaded docs list but not batch_id
        setInfo(data.message || "Upload complete. Check Analysis page.");
      }
    } catch (err) {
      console.error("Upload failed", err);
      if (err.response && err.response.data) {
        const msg =
          err.response.data.detail || err.response.data.message || JSON.stringify(err.response.data);
        setError(`Upload failed: ${msg}`);
      } else {
        setError("Upload failed. Network error or server unreachable.");
      }
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-4xl mx-auto bg-white shadow rounded-lg p-6">
        <h1 className="text-2xl font-semibold text-gray-800 mb-3">Batch Document Upload</h1>
        <p className="text-sm text-gray-600 mb-6">
          Select up to <strong>{MAX_FILES}</strong> student project files (PDF or DOCX). Files will be grouped into a single batch for analysis.
        </p>

        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">Select files</label>

          {/* Use the native input (styled lightly); accept PDF/DOCX only */}
          <input
            type="file"
            multiple
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            onChange={onFilesPicked}
            className="block w-full text-sm text-gray-700 bg-white border border-gray-200 rounded-md p-2"
            disabled={uploading}
          />

          <div className="text-xs text-gray-500 mt-2">
            {selectedFiles.length} file(s) selected
          </div>
        </div>

        {/* selected files list */}
        <div className="mb-4">
          <div className="space-y-2">
            {selectedFiles.length === 0 && (
              <div className="text-sm text-gray-500">No files selected yet.</div>
            )}

            {selectedFiles.map((f, idx) => (
              <div
                key={`${f.name}-${f.size}-${idx}`}
                className="flex items-center justify-between bg-gray-50 p-2 rounded border border-gray-100"
              >
                <div className="text-sm text-gray-700 truncate pr-4">
                  {f.name} <span className="text-xs text-gray-400">({Math.round(f.size / 1024)} KB)</span>
                </div>
                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => removeFile(idx)}
                    className="text-xs text-red-600 hover:underline"
                    disabled={uploading}
                  >
                    Remove
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* error / info */}
        {error && (
          <div className="mb-4 text-sm text-red-700 bg-red-50 p-3 rounded">{error}</div>
        )}
        {info && (
          <div className="mb-4 text-sm text-green-700 bg-green-50 p-3 rounded">{info}</div>
        )}

        <div className="flex items-center justify-between">
          <div className="text-sm text-gray-500">
            Tip: If you have many files, compress them into smaller sizes to reduce upload time.
          </div>

          <div>
            <button
              onClick={onUpload}
              disabled={uploading || selectedFiles.length === 0}
              className={`inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white ${
                uploading ? "bg-blue-300 cursor-not-allowed" : "bg-blue-600 hover:bg-blue-700"
              }`}
            >
              {uploading ? "Uploading..." : "Upload & Analyze"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
