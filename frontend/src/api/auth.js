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

  registerCompany: async (payload) => {
    // { company_name, subdomain, admin_email, admin_password, admin_first_name, admin_last_name }
    const response = await api.post('/auth/register-company', payload);
    return response.data;
  },

  createUser: async (payload) => {
    // Admin-only: { company_id, email, password?, first_name, last_name, role }
    const response = await api.post('/auth/users', payload);
    return response.data;
  },

  changePassword: async (currentPassword, newPassword) => {
    const response = await api.post('/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    });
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
