import React from "react";
import { Link, useNavigate } from "react-router-dom";

export default function Header() {
  const navigate = useNavigate();
  const token = localStorage.getItem("access_token");

  const handleLogout = () => {
    localStorage.clear();
    navigate("/");
  };

  return (
    <header className="bg-white shadow-sm py-4 px-6 flex justify-between items-center">
      <Link to="/" className="text-2xl font-bold text-blue-600">
        Advanced Plagiarism Detector
      </Link>

      <nav className="flex items-center gap-6 text-gray-700 font-medium">
        {/* Public Links */}
        {!token && (
          <>
            <Link to="/" className="hover:text-blue-600">Home</Link>
            <Link to="/register" className="hover:text-blue-600">Register</Link>
            <Link to="/login" className="hover:text-blue-600">Login</Link>
          </>
        )}

        {/* Logged-in Links */}
        {token && (
          <>
            <Link to="/dashboard" className="hover:text-blue-600">Dashboard</Link>
            <Link to="/upload" className="hover:text-blue-600">Upload</Link>
            <Link to="/analysis" className="hover:text-blue-600">Analysis</Link>
            <Link to="/profile" className="hover:text-blue-600">Profile</Link>

            <button
              onClick={handleLogout}
              className="text-red-600 hover:text-red-800"
            >
              Logout
            </button>
          </>
        )}
      </nav>
    </header>
  );
}
