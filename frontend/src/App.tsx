import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { DashboardPage } from "./pages/DashboardPage";
import { QuestionBankPage } from "./pages/QuestionBankPage";
import { CreateExamPage } from "./pages/CreateExamPage";
import { MyExamsPage } from "./pages/MyExamsPage";
import { LiveExamPage } from "./pages/LiveExamPage";
import { ProtectedRoute } from "./routes/ProtectedRoute";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        <Route element={<ProtectedRoute />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/examiner/questions" element={<QuestionBankPage />} />
          <Route path="/examiner/exams/new" element={<CreateExamPage />} />
          <Route path="/exams" element={<MyExamsPage />} />
          <Route path="/exam/:sessionId" element={<LiveExamPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
