import api, { clearAuthStorage } from './axios';

// Wrapper function for auth-related API endpoints.
export const authAPI = {
  login: async (email, password, company = {}) => {
    const response = await api.post('/auth/login', {
      email,
      password,
      ...company,
    });
    return response.data;
  },

  register: async (userData) => {
    // Expected: { subdomain, join_code?, email, password, first_name, last_name }
    const response = await api.post('/auth/register', userData);
    return response.data;
  },

  checkEmail: async (email, subdomain) => {
    const response = await api.post('/auth/check-email', { email, subdomain });
    return response.data;
  },

  getCurrentUser: async () => {
    const response = await api.get('/auth/me');
    return response.data;
  },

  refresh: async (refreshToken) => {
    const response = await api.post('/auth/refresh', null, {
      headers: { Authorization: `Bearer ${refreshToken}` },
    });
    return response.data;
  },

  logout: async () => {
    try {
      if (localStorage.getItem('access_token')) {
        await api.post('/auth/logout');
      }
    } catch {
      // Local logout should still happen even if the token is already invalid.
    } finally {
      clearAuthStorage();
    }
  },
};
