import { Navigate, Route, Routes } from "react-router-dom";
import Chat from "./pages/Chat";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/app" replace />} />
      <Route path="/app" element={<Chat />} />
    </Routes>
  );
}
