import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { User, Mail, Lock, LogOut, Edit3 } from "lucide-react";
import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";

export default function UserProfile() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [passwordData, setPasswordData] = useState({
    old_password: "",
    new_password: "",
  });

  const navigate = useNavigate();

  // 🔹 Fetch user details
  useEffect(() => {
    const fetchUser = async () => {
      try {
        const token = localStorage.getItem("token");
        if (!token) {
          navigate("/login");
          return;
        }

        const res = await fetch("http://127.0.0.1:8000/api/v1/users/me", {
          headers: { Authorization: `Bearer ${token}` },
        });

        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to fetch user");
        setUser(data);
      } catch (err) {
        toast.error(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchUser();
  }, [navigate]);

  // 🔹 Handle password change
  const handlePasswordChange = async (e) => {
    e.preventDefault();
    if (!passwordData.old_password || !passwordData.new_password) {
      toast.error("Please fill in both password fields.");
      return;
    }

    try {
      const token = localStorage.getItem("token");
      const res = await fetch("http://127.0.0.1:8000/api/v1/users/change-password", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(passwordData),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to update password");

      toast.success("Password updated successfully!");
      setPasswordData({ old_password: "", new_password: "" });
    } catch (err) {
      toast.error(err.message);
    }
  };

  // 🔹 Logout function
  const handleLogout = () => {
    localStorage.removeItem("token");
    navigate("/login");
    toast.success("Logged out successfully!");
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-blue-100 to-blue-200">
        <div className="text-blue-600 text-lg font-semibold animate-pulse">
          Loading profile...
        </div>
      </div>
    );
  }

  if (!user) return null;

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-blue-100 to-blue-200 flex items-center justify-center px-6">
      <motion.div
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="bg-white rounded-2xl shadow-lg p-10 w-full max-w-3xl border border-gray-100"
      >
        {/* Header Section */}
        <div className="text-center mb-8">
          <User size={64} className="text-blue-600 mx-auto mb-3" />
          <h1 className="text-3xl font-bold text-gray-800">User Profile</h1>
          <p className="text-gray-500 mt-1">
            Manage your account information and security
          </p>
        </div>

        {/* User Info */}
        <div className="grid sm:grid-cols-2 gap-6 mb-8">
          <div className="flex items-center space-x-3 bg-blue-50 p-4 rounded-lg">
            <User className="text-blue-600" />
            <div>
              <p className="text-gray-600 text-sm">Username</p>
              <p className="font-semibold text-gray-800">{user.full_name || "N/A"}</p>
            </div>
          </div>

          <div className="flex items-center space-x-3 bg-blue-50 p-4 rounded-lg">
            <Mail className="text-blue-600" />
            <div>
              <p className="text-gray-600 text-sm">Email</p>
              <p className="font-semibold text-gray-800">{user.email}</p>
            </div>
          </div>
        </div>

        {/* Change Password */}
        <div className="border-t pt-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4 flex items-center">
            <Lock className="text-blue-600 mr-2" /> Change Password
          </h2>
          <form onSubmit={handlePasswordChange} className="grid sm:grid-cols-2 gap-4">
            <input
              type="password"
              placeholder="Old password"
              value={passwordData.old_password}
              onChange={(e) =>
                setPasswordData({ ...passwordData, old_password: e.target.value })
              }
              className="border rounded-lg px-4 py-2 text-gray-700 bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-400"
            />
            <input
              type="password"
              placeholder="New password"
              value={passwordData.new_password}
              onChange={(e) =>
                setPasswordData({ ...passwordData, new_password: e.target.value })
              }
              className="border rounded-lg px-4 py-2 text-gray-700 bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-400"
            />
            <button
              type="submit"
              className="sm:col-span-2 bg-blue-600 hover:bg-blue-700 text-white py-2 rounded-lg font-medium transition flex items-center justify-center gap-2"
            >
              <Edit3 size={18} /> Update Password
            </button>
          </form>
        </div>

        {/* Logout Button */}
        <div className="text-center mt-10">
          <button
            onClick={handleLogout}
            className="flex items-center justify-center mx-auto text-red-600 hover:text-red-700 font-semibold"
          >
            <LogOut size={18} className="mr-2" /> Logout
          </button>
        </div>
      </motion.div>
    </div>
  );
}
