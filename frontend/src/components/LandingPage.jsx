// src/LandingPage.jsx
import { Routes, Route, Navigate } from "react-router-dom";
import { SignIn, SignUp } from "@clerk/clerk-react";

function LandingPage() {
  return (
    <div className="flex items-center justify-center min-h-screen">
      <Routes>
        {/* Clerk sign-in and sign-up components */}
        <Route
          path="/sign-in/*"
          element={<SignIn routing="path" path="/sign-in" />}
        />
        <Route
          path="/sign-up/*"
          element={<SignUp routing="path" path="/sign-up" />}
        />

        {/* Redirect all other paths to sign-in */}
        <Route path="*" element={<Navigate to="/sign-in" />} />
      </Routes>
    </div>
  );
}

export default LandingPage;
