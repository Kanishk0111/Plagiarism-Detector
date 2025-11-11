import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from 'react-query';
import './App.css';
import { Toaster } from "react-hot-toast";


// Import components (we'll create these later)
import Header from "./components/common/Header.jsx";
import Home from './pages/home';
import Upload from './pages/upload.jsx';
import Analysis from './pages/analysis.jsx';
import Results from './pages/results.jsx';
import Login from "./pages/login.jsx";
import Register from "./pages/register.jsx";

// Create a query client for React Query
const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Router>
        <div className="min-h-screen bg-gray-50">
          <Header />
          <main className="container mx-auto px-4 py-8">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/upload" element={<Upload />} />
              <Route path="/analysis" element={<Analysis />} />
              <Route path="/results/:analysis_id" element={<Results />} />
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />

            </Routes>
          </main>
           {/* 🔥 Toasts for feedback */}
          <Toaster position="top-right" reverseOrder={false} />
        </div>
      </Router>
    </QueryClientProvider>
  );
}

export default App;