import React from "react";
import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "react-query";
import "./App.css";
import { Toaster } from "react-hot-toast";


// Import components
import Dashboard from "./pages/dashboard.jsx";
import Header from "./components/common/Header.jsx";
import Home from "./pages/home";
import Uploadpage from "./pages/upload.jsx";
import Analysis from "./pages/analysis.jsx";
import Results from "./pages/results.jsx";
import Login from "./pages/login.jsx";
import Register from "./pages/register.jsx";
import AnalysisList from "./pages/analysis-list.jsx";
import UserProfile from "./pages/user-profile.jsx";

// Create a query client for React Query
const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <div className="min-h-screen bg-gray-50">
          {/* 🔹 Global Header */}
          <Header />

          {/* 🔹 Main Page Content */}
          <main className="container mx-auto px-4 py-8">
            <Routes>
              {/* 🏠 Home */}
              <Route path="/" element={<Home />} />

              <Route path="/test-dashboard" element={<Dashboard />} />


              {/* 📤 Upload Page */}
              <Route path="/upload" element={<Uploadpage />} />

              <Route path="/analysis" element={<AnalysisList />} />

              {/* 🧠 Analysis (Progress/Status) */}
              <Route path="/analysis/:analysisId" element={<Analysis />} />

              {/* 📊 Results Page */}
              <Route path="/results/:analysisId" element={<Results />} />

              {/* 🔐 Auth Pages */}
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />

              <Route path="/profile" element={<UserProfile />} />

              {/* 🧭 Fallback */}
              <Route
                path="*"
                element={
                  <div className="text-center py-20">
                    <h1 className="text-3xl font-bold text-red-600">
                      404 — Page Not Found
                    </h1>
                    <p className="text-gray-500 mt-2">
                      The page you’re looking for doesn’t exist.
                    </p>
                  </div>
                }
              />
            </Routes>
            
          </main>

          {/* 🔔 Toast Notifications */}
          <Toaster position="top-right" reverseOrder={false} />
        </div>
      </Router>
    </QueryClientProvider>
  );
}

export default App;
