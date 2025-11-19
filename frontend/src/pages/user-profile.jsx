import React, { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  User,
  Mail,
  Lock,
  LogOut,
  Edit3,
  Building,
  ChevronDown,
  ChevronUp,
  Save,
  X
} from "lucide-react";
import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";

export default function UserProfile() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const [editMode, setEditMode] = useState(false);
  const [showPasswordPanel, setShowPasswordPanel] = useState(false);

  const [passwordData, setPasswordData] = useState({
    old_password: "",
    new_password: "",
  });

  const [profileForm, setProfileForm] = useState({
    full_name: "",
    username: "",
    organization: "",
    email: "",
  });

  const navigate = useNavigate();

  // Fetch user
  useEffect(() => {
    const fetchUser = async () => {
      try {
        const token = localStorage.getItem("access_token");

        const res = await fetch("http://127.0.0.1:8000/api/v1/auth/me", {
          headers: { Authorization: `Bearer ${token}` },
        });

        const data = await res.json();
        if (!res.ok) throw new Error(data.detail);

        setUser(data);
        setProfileForm({
          full_name: data.full_name,
          username: data.username,
          organization: data.organization,
          email: data.email,
        });

      } catch (err) {
        toast.error("Failed to load profile");
      } finally {
        setLoading(false);
      }
    };

    fetchUser();
  }, []);

  // Handle profile update
  const handleProfileUpdate = async () => {
    try {
      const token = localStorage.getItem("access_token");

      const res = await fetch("http://127.0.0.1:8000/api/v1/me/update", {
        method: "PUT",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(profileForm),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail);

      setUser(data.user);
      setEditMode(false);

      toast.success("Profile updated successfully");
    } catch (err) {
      toast.error(err.message);
    }
  };

  // Handle password change
  const handlePasswordChange = async (e) => {
    e.preventDefault();
    try {
      const token = localStorage.getItem("access_token");

      const res = await fetch("http://127.0.0.1:8000/api/v1/change-password", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(passwordData),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail);

      setPasswordData({ old_password: "", new_password: "" });
      setShowPasswordPanel(false);

      toast.success("Password updated");
    } catch (err) {
      toast.error(err.message);
    }
  };

  // Logout
  const handleLogout = () => {
    localStorage.removeItem("access_token");
    navigate("/");
  };

  if (loading)
    return (
      <div className="min-h-screen flex items-center justify-center">
        Loading...
      </div>
    );

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-blue-100 to-blue-200 flex items-center justify-center p-6">

      <motion.div
        initial={{ opacity: 0, y: 25 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-white p-8 rounded-2xl shadow-lg w-full max-w-3xl"
      >
        {/* HEADER */}
        <div className="text-center mb-10">
          <User size={64} className="text-blue-600 mx-auto mb-3" />
          <h1 className="text-3xl font-bold text-gray-900">User Profile</h1>
          <p className="text-gray-500">Manage your account & security</p>
        </div>

        {/* PERSONAL INFO CARD */}
        <div className="bg-blue-50 p-6 rounded-xl shadow-inner mb-8">

          <h2 className="text-xl font-semibold text-gray-800 flex items-center gap-2 mb-4">
            <User className="text-blue-600" /> Personal Information
          </h2>

          {!editMode ? (
            <>
              {/* VIEW MODE */}
              <div className="grid sm:grid-cols-2 gap-4 mb-4">

                <div className="p-4 bg-white rounded-lg border">
                  <p className="text-gray-500 text-sm flex items-center gap-2">
                    <User size={18} /> Full Name
                  </p>
                  <p className="font-semibold">{user?.full_name}</p>
                </div>

                <div className="p-4 bg-white rounded-lg border">
                  <p className="text-gray-500 text-sm flex items-center gap-2">
                    <Mail size={18} /> Email
                  </p>
                  <p className="font-semibold">{user?.email}</p>
                </div>

                <div className="p-4 bg-white rounded-lg border">
                  <p className="text-gray-500 text-sm flex items-center gap-2">
                    <User size={18} /> Username
                  </p>
                  <p className="font-semibold">{user?.username}</p>
                </div>

                <div className="p-4 bg-white rounded-lg border">
                  <p className="text-gray-500 text-sm flex items-center gap-2">
                    <Building size={18} /> Organization
                  </p>
                  <p className="font-semibold">{user?.organization}</p>
                </div>
              </div>

              <button
                onClick={() => setEditMode(true)}
                className="bg-blue-600 hover:bg-blue-700 text-white px-5 py-2 rounded-lg flex items-center gap-2"
              >
                <Edit3 size={18} /> Edit Profile
              </button>
            </>
          ) : (
            <>
              {/* EDIT MODE */}
              <div className="grid sm:grid-cols-2 gap-4 mb-4">
                <input
                  className="p-2 border rounded-lg"
                  placeholder="Full Name"
                  value={profileForm.full_name}
                  onChange={(e) =>
                    setProfileForm({ ...profileForm, full_name: e.target.value })
                  }
                />
                <input
                  className="p-2 border rounded-lg"
                  placeholder="Email"
                  value={profileForm.email}
                  disabled
                />
                <input
                  className="p-2 border rounded-lg"
                  placeholder="Username"
                  value={profileForm.username}
                  onChange={(e) =>
                    setProfileForm({ ...profileForm, username: e.target.value })
                  }
                />
                <input
                  className="p-2 border rounded-lg"
                  placeholder="Organization"
                  value={profileForm.organization}
                  onChange={(e) =>
                    setProfileForm({ ...profileForm, organization: e.target.value })
                  }
                />
              </div>

              <div className="flex gap-3">
                <button
                  onClick={handleProfileUpdate}
                  className="bg-green-600 hover:bg-green-700 text-white px-5 py-2 rounded-lg flex items-center gap-2"
                >
                  <Save size={18} /> Save
                </button>
                <button
                  onClick={() => setEditMode(false)}
                  className="bg-gray-300 hover:bg-gray-400 text-gray-700 px-5 py-2 rounded-lg flex items-center gap-2"
                >
                  <X size={18} /> Cancel
                </button>
              </div>
            </>
          )}
        </div>

        {/* SECURITY SETTINGS CARD */}
        <div className="bg-blue-50 p-6 rounded-xl shadow-inner">

          <div
            className="flex justify-between items-center cursor-pointer"
            onClick={() => setShowPasswordPanel(!showPasswordPanel)}
          >
            <h2 className="text-xl font-semibold text-gray-800 flex items-center gap-2">
              <Lock className="text-blue-600" /> Security Settings
            </h2>

            {showPasswordPanel ? <ChevronUp /> : <ChevronDown />}
          </div>

          <AnimatePresence>
            {showPasswordPanel && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                className="overflow-hidden"
              >
                <form onSubmit={handlePasswordChange} className="mt-4 grid sm:grid-cols-2 gap-4">
                  <input
                    type="password"
                    placeholder="Old password"
                    className="p-2 border rounded-lg"
                    value={passwordData.old_password}
                    onChange={(e) =>
                      setPasswordData({ ...passwordData, old_password: e.target.value })
                    }
                  />

                  <input
                    type="password"
                    placeholder="New password"
                    className="p-2 border rounded-lg"
                    value={passwordData.new_password}
                    onChange={(e) =>
                      setPasswordData({ ...passwordData, new_password: e.target.value })
                    }
                  />

                  <button
                    type="submit"
                    className="sm:col-span-2 bg-blue-600 hover:bg-blue-700 text-white py-2 rounded-lg flex items-center justify-center gap-2"
                  >
                    <Edit3 size={18} /> Update Password
                  </button>
                </form>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* LOGOUT */}
        <button
          onClick={handleLogout}
          className="mt-10 flex items-center justify-center text-red-600 hover:text-red-700 font-semibold mx-auto"
        >
          <LogOut size={18} className="mr-2" /> Logout
        </button>

      </motion.div>
    </div>
  );
}
