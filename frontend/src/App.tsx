import { Routes, Route, Navigate } from "react-router-dom";
import Home from "@/pages/Home";
import ChatPage from "@/pages/ChatPage";
import ConsolePage from "@/pages/ConsolePage";
import LoginPage from "@/pages/LoginPage";
import RegisterPage from "@/pages/RegisterPage";
import { AuthProvider } from '@/contexts/authContext';
import { useContext } from 'react';
import { AuthContext } from '@/contexts/authContext';

const AppRoutes = () => {
  const { isAuthenticated } = useContext(AuthContext);

  return (
    <Routes>
      {/* 1. 根路径处理：如果已登录，直接去 console；否则看 Home */}
      <Route path="/" element={
        isAuthenticated ? <Navigate to="/console" replace /> : <Home />
      } />

      {/* 2. 登录/注册页处理：如果已登录，没必要再看登录页，直接去 console */}
      <Route path="/login" element={
        isAuthenticated ? <Navigate to="/console" replace /> : <LoginPage />
      } />
      <Route path="/register" element={
        isAuthenticated ? <Navigate to="/console" replace /> : <RegisterPage />
      } />

      {/* 3. 受保护路由 */}
      <Route path="/chat" element={
        isAuthenticated ? <ChatPage /> : <Navigate to="/login" replace />
      } />

      <Route path="/console" element={
        isAuthenticated ? <ConsolePage /> : <Navigate to="/login" replace />
      } />
      
      <Route path="/home" element={<Home />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

// Protected route component
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated } = useContext(AuthContext);
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  
  return <>{children}</>;
};

export default function App() {
  return (
    <AuthProvider>
      <AppRoutes />
    </AuthProvider>
    // <AuthProvider>
    //   <Routes>
    //     <Route path="/" element={<Home />} />
    //     <Route path="/login" element={<LoginPage />} />
    //     <Route path="/register" element={<RegisterPage />} />
    //     <Route path="/chat" element={
    //       <ProtectedRoute>
    //         <ChatPage />
    //       </ProtectedRoute>
    //     } />
    //     <Route path="/home" element={<Home />} />
    //     <Route path="/other" element={<div className="text-center text-xl">Other Page - Coming Soon</div>} />
    //     <Route path="*" element={<Navigate to="/" replace />} />
    //   </Routes>
    // </AuthProvider>
  );
}
