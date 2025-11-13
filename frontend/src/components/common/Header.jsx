import React from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

export default function Header() {
  const location = useLocation();
  const navigate = useNavigate();
  const token = localStorage.getItem("token");

  const handleLogout = () => {
    localStorage.removeItem("token");
    navigate("/login");
  };

  // Public vs Authenticated nav items
  const navItems = token
    ? [
        { name: "Home", path: "/" },
        { name: "Upload", path: "/upload" },
        { name: "Analysis", path: "/analysis" },
        { name: "Profile", path: "/profile" },
        { name: "Logout", action: handleLogout, isButton: true },
      ]
    : [
        { name: "Home", path: "/" },
        { name: "Register", path: "/register" },
        { name: "Login", path: "/login" },
      ];

  return (
    <header className="bg-white shadow-sm sticky top-0 z-50">
      <div className="max-w-7xl mx-auto flex justify-between items-center py-4 px-6">
        <Link
          to="/"
          className="text-2xl font-bold text-blue-600 hover:text-blue-700 transition"
        >
          Advanced Plagiarism Detector
        </Link>

        <nav className="flex space-x-6 text-gray-700 font-medium">
          {navItems.map((item) =>
            item.isButton ? (
              <button
                key={item.name}
                onClick={item.action}
                className="text-red-500 hover:text-red-600 font-semibold"
              >
                {item.name}
              </button>
            ) : (
              <Link
                key={item.path}
                to={item.path}
                className={`${
                  location.pathname === item.path
                    ? "text-blue-600 font-semibold"
                    : "hover:text-blue-500"
                }`}
              >
                {item.name}
              </Link>
            )
          )}
        </nav>
      </div>
    </header>
  );
}
