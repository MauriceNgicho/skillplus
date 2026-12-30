import { useState } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { authAPI } from '../../api/auth';
import { useToast } from '../../context/ToastContext';
import Navbar from '../../components/layout/Navbar';
import PageTransition from '../../components/common/PageTransition';

function ManagerUsers() {
  const { user } = useAuth();
  const { showToast } = useToast();

  const [form, setForm] = useState({
    first_name: '',
    last_name: '',
    email: '',
    role: 'employee',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [created, setCreated] = useState(null);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setCreated(null);
    setLoading(true);

    try {
      const payload = {
        company_id: user.company_id,
        email: form.email.trim().toLowerCase(),
        first_name: form.first_name.trim(),
        last_name: form.last_name.trim(),
        role: form.role,
      };
      const data = await authAPI.createUser(payload);
      setCreated(data);
      showToast('User created. Share the temporary password securely.', 'success');
      setForm({ first_name: '', last_name: '', email: '', role: 'employee' });
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to create user.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <PageTransition>
      <div className="min-h-screen bg-gray-100">
        <Navbar />
        <div className="max-w-3xl mx-auto px-4 py-8">
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-800">Team members</h1>
            <p className="text-gray-600 mt-1">
              Create employee or manager accounts. New users get a temporary password and must change it on first login.
            </p>
          </div>

          <div className="bg-white rounded-lg shadow-md p-6 mb-6">
            <h2 className="text-xl font-semibold text-gray-800 mb-4">Create user</h2>

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-4">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">First name</label>
                  <input name="first_name" value={form.first_name} onChange={handleChange} required
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Last name</label>
                  <input name="last_name" value={form.last_name} onChange={handleChange} required
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none" />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Email</label>
                <input name="email" type="email" value={form.email} onChange={handleChange} required
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none" placeholder="person@company.com" />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Role</label>
                <select name="role" value={form.role} onChange={handleChange}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none">
                  <option value="employee">Employee</option>
                  <option value="manager">Manager</option>
                  <option value="admin">Admin</option>
                </select>
              </div>

              <button type="submit" disabled={loading}
                className="bg-blue-600 text-white px-6 py-2 rounded-lg font-semibold hover:bg-blue-700 transition disabled:opacity-50">
                {loading ? 'Creating...' : 'Create user'}
              </button>
            </form>
          </div>

        </div>
      </div>

      {created && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md p-6">
            <div className="flex items-start justify-between mb-4">
              <div>
                <h3 className="text-xl font-bold text-gray-800">User created</h3>
                <p className="text-sm text-gray-500 mt-1">
                  Copy these credentials now. The temporary password is shown only once.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setCreated(null)}
                aria-label="Close credentials dialog"
                className="text-gray-400 hover:text-gray-700 text-2xl leading-none"
              >
                ×
              </button>
            </div>

            <div className="bg-gray-50 border border-gray-200 rounded-lg p-4 space-y-2 text-sm">
              <div><span className="font-medium text-gray-700">Name:</span> {created.user?.full_name}</div>
              <div><span className="font-medium text-gray-700">Email:</span> {created.user?.email}</div>
              <div><span className="font-medium text-gray-700">Role:</span> {created.user?.role}</div>
              <div>
                <span className="font-medium text-gray-700">Temporary password:</span>{' '}
                <code className="bg-white border border-gray-300 px-2 py-1 rounded text-gray-900 font-semibold">
                  {created.temporary_password || 'Not returned by the server'}
                </code>
              </div>
            </div>

            <div className="mt-5 flex gap-3">
              <button
                type="button"
                onClick={() => navigator.clipboard?.writeText(created.temporary_password || '')}
                className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-lg font-semibold hover:bg-blue-700"
              >
                Copy password
              </button>
              <button
                type="button"
                onClick={() => setCreated(null)}
                className="flex-1 bg-gray-200 text-gray-800 px-4 py-2 rounded-lg font-semibold hover:bg-gray-300"
              >
                Done
              </button>
            </div>

            <p className="text-xs text-gray-500 mt-4">
              The user will be required to change this password on first login.
            </p>
          </div>
        </div>
      )}
    </PageTransition>
  );
}

export default ManagerUsers;
