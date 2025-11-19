// frontend/src/App.js
import React from "react";
import {
  BrowserRouter as Router,
  Routes,
  Route,
} from "react-router-dom";
import { QueryClient, QueryClientProvider } from "react-query";
import "./App.css";
import { Toaster } from "react-hot-toast";

// Protected route wrapper
import ProtectedRoute from "./components/common/ProtectedRoutes.jsx";

// Components
import Header from "./components/common/Header.jsx";

// Pages
import Dashboard from "./pages/dashboard.jsx";
import Home from "./pages/home.jsx";
import Uploadpage from "./pages/upload.jsx";
import Analysis from "./pages/analysis.jsx";        // NEW COMBINED PAGE
import Results from "./pages/results.jsx";
import Login from "./pages/login.jsx";
import Register from "./pages/register.jsx";
import AnalysisList from "./pages/analysis-list.jsx";
import UserProfile from "./pages/user-profile.jsx";
import UploadProjectSubmissions from "./pages/UploadProjectSubmissions";
import ProjectSubmissionStatus from "./pages/ProjectSubmissionStatus";


const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <div className="min-h-screen bg-gray-50">
          {/* Global header */}
          <Header />

          {/* Routed content */}
          <main className="container mx-auto px-4 py-8">
            <Routes>

              {/* Public pages */}
              <Route path="/" element={<Home />} />
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />

              {/* Protected pages */}
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <Dashboard />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/upload"
                element={
                  <ProtectedRoute>
                    <Uploadpage />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/analysis"
                element={
                  <ProtectedRoute>
                    <AnalysisList />
                  </ProtectedRoute>
                }
              />

              {/** 🔥 UPDATED: use /analysis/:id so it matches analysis.jsx */}
              <Route
                path="/analysis/:analysisId"
                element={
                  <ProtectedRoute>
                    <Analysis />
                  </ProtectedRoute>
                }
              />

              {/** If results page is still needed */}
              <Route
                path="/results/:id"
                element={
                  <ProtectedRoute>
                    <Results />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/profile"
                element={
                  <ProtectedRoute>
                    <UserProfile />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/project-submissions"
                element={
                  <ProtectedRoute>
                    <UploadProjectSubmissions />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/project-submissions/:batchId"
                element={
                  <ProtectedRoute>
                    <ProjectSubmissionStatus />
                  </ProtectedRoute>
                }
              />

              {/* 404 fallback */}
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

          <Toaster position="top-right" reverseOrder={false} />
        </div>
      </Router>
    </QueryClientProvider>
  );
}

export default App;
