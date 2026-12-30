import { createContext, useState } from 'react';
import { authAPI } from '../api/auth';
import { clearAuthStorage, getStoredUser, storeAuth } from '../api/axios';

export const AuthContext = createContext();

const getInitialUser = () => {
  const token = localStorage.getItem('access_token');
  const savedUser = getStoredUser();
  if (token && savedUser) return savedUser;
  if (!token) clearAuthStorage();
  return null;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(getInitialUser);
  const [loading] = useState(false);

  const login = async (email, password, company = {}) => {
    const data = await authAPI.login(email, password, company);
    storeAuth(data);
    setUser(data.user);
    return data;
  };

  const logout = async () => {
    await authAPI.logout();
    setUser(null);
  };

  const refreshUser = (nextUser) => {
    if (nextUser) {
      localStorage.setItem('user', JSON.stringify(nextUser));
      setUser(nextUser);
    }
  };

  const completePasswordChange = async (currentPassword, newPassword) => {
    const data = await authAPI.changePassword(currentPassword, newPassword);
    storeAuth(data);
    setUser(data.user);
    return data;
  };

  const value = {
    user,
    login,
    logout,
    refreshUser,
    completePasswordChange,
    loading,
    isAuthenticated: !!user,
    mustChangePassword: !!user?.must_change_password,
    isAdmin: user?.role === 'admin',
    isManager: user?.role === 'manager' || user?.role === 'admin',
    isEmployee: user?.role === 'employee',
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};
