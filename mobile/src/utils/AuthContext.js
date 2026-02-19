import React, { createContext, useState, useContext, useEffect } from 'react';
import { authService } from '../services/auth';

const AuthContext = createContext({});

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [role, setRole] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    try {
      const userData = await authService.getCurrentUser();
      if (userData) {
        setUser(userData.user);
        setRole(userData.role);
      }
    } catch (error) {
      console.error('Auth check failed:', error);
    } finally {
      setLoading(false);
    }
  };

  const login = async (email, password, role) => {
    const data = await authService.login(email, password, role);
    setUser(data.user);
    setRole(data.role);
    return data;
  };

  const logout = async () => {
    await authService.logout();
    setUser(null);
    setRole(null);
  };

  const register = async (data, userRole) => {
    let result;
    if (userRole === 'customer') {
      result = await authService.registerCustomer(data);
    } else if (userRole === 'business') {
      result = await authService.registerBusiness(data);
    }
    setUser(result.user);
    setRole(result.role);
    return result;
  };

  return (
    <AuthContext.Provider value={{ user, role, loading, login, logout, register }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
