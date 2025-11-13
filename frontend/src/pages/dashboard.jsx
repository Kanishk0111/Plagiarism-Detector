import React, { useEffect, useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { motion } from "framer-motion";
import { FileText, BarChart2, User, LogOut, UploadCloud } from "lucide-react";
import toast from "react-hot-toast";

export default function Dashboard() {
  const [user, setUser] = useState(null);
  const [stats, setStats] = useState({ uploads: 0, completed: 0 });
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const token = localStorage.getItem("token");

  // Redirect to login if not authenticated
  useEffect(() => {
    if (!token) {
      navigate("/login");
      return;
    }

    const fetchUser = async () => {
      try {
        const res = await fetch("http://127.0.0.1:8000/api/v1/users/me", {
          headers: { Authorization: `Bearer ${token}` },
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to fetch user");
        setUser(data);
      } catch (err) {
        toast.error(err.message);
        navigate("/login");
      } finally {
        setLoading(false);
      }
    };

    fetchUser();
  }, [navigate, token]);

  const handleLogout = () => {
    localStorage.removeItem("token");
    toast.success("Logged out successfully!");
    navigate("/login");
  };

  if (loading)
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-blue-100 to-blue-200 text-blue-700 font-medium">
        Loading your dashboard...
      </div>
    );

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-blue-100 to-blue-200 text-gray-800">
      {/* ===== HEADER ===== */}
      <header className="bg-white/80 backdrop-blur-md shadow-sm sticky top-0 z-50 border-b border-gray-200">
        <div className="max-w-7xl mx-auto flex justify-between items-center py-4 px-6">
          <h1 className="text-2xl font-bold text-blue-700">
            Advanced Plagiarism Detector
          </h1>

          <nav className="flex items-center gap-6 text-gray-700 font-medium">
            <Link to="/upload" className="hover:text-blue-600 flex items-center gap-1">
              <UploadCloud size={18} /> Upload
            </Link>
            <Link to="/analysis" className="hover:text-blue-600 flex items-center gap-1">
              <BarChart2 size={18} /> View Analysis
            </Link>
            <Link to="/profile" className="hover:text-blue-600 flex items-center gap-1">
              <User size={18} /> My Profile
            </Link>
            <button
              onClick={handleLogout}
              className="text-red-600 hover:text-red-700 flex items-center gap-1"
            >
              <LogOut size={18} /> Logout
            </button>
          </nav>
        </div>
      </header>

      {/* ===== MAIN CONTENT ===== */}
      <main className="max-w-6xl mx-auto py-16 px-6">
        {/* Welcome Section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-center mb-12"
        >
          <h2 className="text-4xl font-bold text-blue-700 mb-3">
            Welcome back, {user?.full_name || user?.username || "User"} 👋
          </h2>
          <p className="text-gray-600 text-lg">
            Here’s a quick look at your plagiarism analysis activity.
          </p>
        </motion.div>

        {/* Quick Stats */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3, duration: 0.6 }}
          className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6 mb-16"
        >
          <StatCard
            title="Total Uploads"
            value={stats.uploads || 8}
            icon={<UploadCloud size={36} className="text-blue-600" />}
          />
          <StatCard
            title="Completed Analyses"
            value={stats.completed || 5}
            icon={<FileText size={36} className="text-green-600" />}
          />
          <StatCard
            title="Average Similarity"
            value="23%"
            icon={<BarChart2 size={36} className="text-indigo-600" />}
          />
        </motion.div>

        {/* Action Shortcuts */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.5, duration: 0.8 }}
          className="grid sm:grid-cols-2 lg:grid-cols-3 gap-8"
        >
          <ActionCard
            title="Upload New Document"
            desc="Start a new plagiarism check using global or internal comparison."
            link="/upload"
            icon={<UploadCloud size={40} className="text-blue-600" />}
          />
          <ActionCard
            title="View All Reports"
            desc="Review your completed plagiarism analyses and download reports."
            link="/analysis"
            icon={<FileText size={40} className="text-indigo-600" />}
          />
          <ActionCard
            title="Manage Profile"
            desc="Update your details, change password, and manage account settings."
            link="/profile"
            icon={<User size={40} className="text-green-600" />}
          />
        </motion.div>
      </main>

      {/* ===== FOOTER ===== */}
      <footer className="bg-white/70 backdrop-blur-md mt-20 py-6 text-center text-sm text-gray-700 border-t border-gray-200">
        <p>© {new Date().getFullYear()} Advanced Plagiarism Detector</p>
      </footer>
    </div>
  );
}

/* ===== STAT CARD ===== */
function StatCard({ title, value, icon }) {
  return (
    <div className="bg-white/90 backdrop-blur-md rounded-xl shadow-md p-6 flex items-center space-x-4 border border-gray-100">
      <div className="p-3 bg-blue-50 rounded-lg">{icon}</div>
      <div>
        <h4 className="text-gray-600 text-sm font-medium">{title}</h4>
        <p className="text-2xl font-bold text-blue-700">{value}</p>
      </div>
    </div>
  );
}

/* ===== ACTION CARD ===== */
function ActionCard({ title, desc, link, icon }) {
  return (
    <motion.div
      whileHover={{ scale: 1.04 }}
      className="bg-white/90 backdrop-blur-md rounded-2xl shadow-lg p-8 text-center border border-gray-100 hover:shadow-xl transition-all"
    >
      <div className="flex justify-center mb-4">{icon}</div>
      <h3 className="text-lg font-semibold text-gray-800 mb-2">{title}</h3>
      <p className="text-gray-600 text-sm mb-6">{desc}</p>
      <Link
        to={link}
        className="text-blue-600 font-medium hover:underline hover:text-blue-700"
      >
        Go →
      </Link>
    </motion.div>
  );
}
