import { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { useToast } from '../../context/ToastContext';
import PasswordInput from '../../components/common/PasswordInput';

function ChangePassword() {
  const navigate = useNavigate();
  const { user, mustChangePassword, completePasswordChange, logout } = useAuth();
  const { showToast } = useToast();

  const [form, setForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  if (!user) return <Navigate to="/login" replace />;
  if (!mustChangePassword) {
    return <Navigate to={user.role === 'employee' ? '/dashboard' : '/manager/dashboard'} replace />;
  }

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (form.new_password !== form.confirm_password) {
      setError('New passwords do not match.');
      return;
    }

    setLoading(true);
    try {
      const data = await completePasswordChange(form.current_password, form.new_password);
      showToast('Password updated successfully.', 'success');
      const nextUser = data.user;
      navigate(nextUser.role === 'employee' ? '/dashboard' : '/manager/dashboard');
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to change password.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md p-8">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-800 mb-2">Change your password</h1>
          <p className="text-gray-600">
            {mustChangePassword
              ? 'A temporary password was used. You must set a new password before continuing.'
              : 'Update your password.'}
          </p>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <PasswordInput
            id="current_password"
            name="current_password"
            label="Current password"
            value={form.current_password}
            onChange={handleChange}
            required
            autoComplete="current-password"
          />

          <PasswordInput
            id="new_password"
            name="new_password"
            label="New password"
            value={form.new_password}
            onChange={handleChange}
            placeholder="At least 8 characters"
            required
            minLength={8}
            autoComplete="new-password"
          />

          <PasswordInput
            id="confirm_password"
            name="confirm_password"
            label="Confirm new password"
            value={form.confirm_password}
            onChange={handleChange}
            required
            minLength={8}
            autoComplete="new-password"
          />

          <button type="submit" disabled={loading}
            className="w-full bg-blue-600 text-white py-3 rounded-lg font-semibold hover:bg-blue-700 focus:ring-4 focus:ring-blue-300 transition disabled:opacity-50 disabled:cursor-not-allowed">
            {loading ? 'Updating password...' : 'Update password'}
          </button>
        </form>

        <button
          type="button"
          onClick={async () => { await logout(); navigate('/login'); }}
          className="mt-4 w-full text-sm text-gray-600 hover:text-gray-800"
        >
          Log out
        </button>
      </div>
    </div>
  );
}

export default ChangePassword;
