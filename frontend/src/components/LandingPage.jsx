// src/LandingPage.jsx
import { Routes, Route, Navigate } from "react-router-dom";
import { SignIn, SignUp } from "@clerk/clerk-react";

function LandingPage() {
  return (
    <Routes>
      {/* These routes render the Clerk sign-in and sign-up components */}
      <Route path="/sign-in/*" element={<SignIn routing="path" path="/sign-in" />} />
      <Route path="/sign-up/*" element={<SignUp routing="path" path="/sign-up" />} />
      
      {/* Any other path will redirect to the sign-in page */}
      <Route path="*" element={<Navigate to="/sign-in" />} />
    </Routes>
  );
}

export default LandingPage;