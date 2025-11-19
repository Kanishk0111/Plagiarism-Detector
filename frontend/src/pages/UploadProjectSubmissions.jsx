import React, { useState } from "react";
import axios from "axios";
import API_BASE_URL from "../config";

import { useNavigate } from "react-router-dom";

export default function UploadProjectSubmissions() {
  const [files, setFiles] = useState([]);
  const [batchName, setBatchName] = useState("");
  const [error, setError] = useState(null);
  const [info, setInfo] = useState(null);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const MAX_FILES = 70;
  const ALLOWED = ["pdf", "docx", "txt"];

  function onFilesPicked(e) {
    setError(null);
    const selected = Array.from(e.target.files);

    if (selected.length > MAX_FILES) {
      setError(`You can upload max ${MAX_FILES} files`);
      return;
    }

    const invalid = selected.filter(f => !ALLOWED.includes(f.name.split(".").pop().toLowerCase()));

    if (invalid.length > 0) {
      setError(`Invalid files: ${invalid.map(f => f.name).join(", ")}`);
      return;
    }

    setFiles(selected);
  }

  async function upload() {
    if (!batchName.trim()) {
      setError("Please enter a batch name");
      return;
    }

    if (files.length === 0) {
      setError("Please choose at least one file");
      return;
    }

    const token = localStorage.getItem("access_token");
    if (!token) {
      setError("Token missing. Login again.");
      return;
    }

    const form = new FormData();
    form.append("batch_name", batchName);
    form.append("comparison_mode", "cross_compare");
    form.append("auto_analyze", "true");

    files.forEach(f => form.append("files", f));

    try {
      setLoading(true);

      const res = await axios.post(
        `${API_BASE_URL}/api/v1/submissions/upload-submissions`,
        form,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          }
        }
      );

      const data = res.data;

      setInfo("Upload successful!");

      if (data.batch_id) {
        setTimeout(() => {
          navigate(`/project-submissions/${data.batch_id}`);
        }, 1000);
      }
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || "Upload failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-3xl mx-auto bg-white shadow rounded-lg p-6">
        <h1 className="text-2xl font-semibold text-gray-800 mb-4">
          Upload Project Submissions
        </h1>

        <p className="text-gray-600 mb-4">
          Upload up to 70 files (PDF, DOCX, TXT). These will be analyzed in a single batch.
        </p>

        <input
          type="text"
          placeholder="Enter batch name (e.g., CS101_Projects)"
          className="w-full border p-2 rounded mb-4"
          value={batchName}
          onChange={(e) => setBatchName(e.target.value)}
        />

        <input
          type="file"
          multiple
          onChange={onFilesPicked}
          accept=".pdf,.docx,.txt"
          className="border p-2 rounded w-full mb-4"
        />

        <p className="text-sm text-gray-500 mb-4">
          {files.length} file(s) selected
        </p>

        {error && <div className="bg-red-50 text-red-700 p-3 rounded mb-4">{error}</div>}
        {info && <div className="bg-green-50 text-green-700 p-3 rounded mb-4">{info}</div>}

        <button
          onClick={upload}
          disabled={loading}
          className={`px-4 py-2 rounded text-white ${
            loading ? "bg-blue-300" : "bg-blue-600 hover:bg-blue-700"
          }`}
        >
          {loading ? "Uploading..." : "Upload & Analyze"}
        </button>
      </div>
    </div>
  );
}
