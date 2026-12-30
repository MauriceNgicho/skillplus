import { useState } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { authAPI } from '../../api/auth';
import { storeAuth } from '../../api/axios';
import { useAuth } from '../../hooks/useAuth';
import { useToast } from '../../context/ToastContext';
import PasswordInput from '../../components/common/PasswordInput';
import { BILLING_PERIOD, PLANS, formatPlanPrice, getPlan } from '../../constants/plans';

function RegisterCompany() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { user, refreshUser } = useAuth();
  const { showToast } = useToast();

  const [form, setForm] = useState({
    company_name: '',
    subdomain: '',
    admin_first_name: '',
    admin_last_name: '',
    admin_email: '',
    admin_password: '',
    confirmPassword: '',
    subscription_plan: getPlan(searchParams.get('plan')).key,
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  if (user) {
    if (user.must_change_password) return <Navigate to="/change-password" replace />;
    return <Navigate to={user.role === 'employee' ? '/dashboard' : '/manager/dashboard'} replace />;
  }

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (form.admin_password !== form.confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setLoading(true);
    try {
      const payload = {
        company_name: form.company_name.trim(),
        subdomain: form.subdomain.trim().toLowerCase(),
        admin_first_name: form.admin_first_name.trim(),
        admin_last_name: form.admin_last_name.trim(),
        admin_email: form.admin_email.trim().toLowerCase(),
        admin_password: form.admin_password,
        subscription_plan: form.subscription_plan,
      };

      const data = await authAPI.registerCompany(payload);
      storeAuth(data);
      refreshUser(data.user);
      showToast('Company created. Welcome to SkillPlus!', 'success');
      navigate('/manager/dashboard');
    } catch (err) {
      setError(err.response?.data?.error || 'Company registration failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const selectedPlan = getPlan(form.subscription_plan);

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center p-4 py-10">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-2xl p-8">
        <div className="text-center mb-8">
          <Link to="/" className="inline-block text-3xl font-bold text-gray-800 mb-2">
            SkillPlus
          </Link>
          <p className="text-gray-600">Register your company</p>
          <p className="text-xs text-gray-500 mt-2">Creates your company workspace and the first admin account.</p>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-5">
          <fieldset>
            <legend className="block text-sm font-medium text-gray-700 mb-2">
              Choose your subscription plan
            </legend>
            <div className="grid sm:grid-cols-3 gap-3">
              {PLANS.map((plan) => {
                const selected = form.subscription_plan === plan.key;
                return (
                  <label
                    key={plan.key}
                    className={`cursor-pointer rounded-xl border-2 p-4 transition ${
                      selected
                        ? 'border-blue-600 bg-blue-50 shadow-sm'
                        : 'border-gray-200 hover:border-blue-300'
                    }`}
                  >
                    <input
                      type="radio"
                      name="subscription_plan"
                      value={plan.key}
                      checked={selected}
                      onChange={handleChange}
                      className="sr-only"
                    />
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-gray-900">{plan.name}</span>
                      {plan.popular && (
                        <span className="text-[10px] font-bold uppercase bg-yellow-300 text-blue-900 px-2 py-0.5 rounded-full">
                          Popular
                        </span>
                      )}
                    </div>
                    <p className="mt-2 text-xl font-bold text-blue-700">
                      {formatPlanPrice(plan)}
                      {plan.priceMonthlyUsd > 0 && (
                        <span className="text-xs font-normal text-gray-500">/{BILLING_PERIOD}</span>
                      )}
                    </p>
                    <p className="mt-1 text-xs text-gray-500">Up to {plan.maxUsers} users</p>
                  </label>
                );
              })}
            </div>
            <p className="mt-2 text-xs text-gray-500">
              {selectedPlan.name}: {selectedPlan.features.join(' · ')}. No payment is collected during signup.
            </p>
          </fieldset>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="company_name" className="block text-sm font-medium text-gray-700 mb-2">Company name</label>
              <input id="company_name" name="company_name" type="text" required value={form.company_name} onChange={handleChange}
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none transition" placeholder="Acme Inc" />
            </div>

            <div>
              <label htmlFor="subdomain" className="block text-sm font-medium text-gray-700 mb-2">Company subdomain</label>
              <input id="subdomain" name="subdomain" type="text" required value={form.subdomain} onChange={handleChange}
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none transition" placeholder="acme" />
              <p className="mt-1 text-xs text-gray-500">Used to identify your company workspace.</p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="admin_first_name" className="block text-sm font-medium text-gray-700 mb-2">Admin first name</label>
              <input id="admin_first_name" name="admin_first_name" type="text" required value={form.admin_first_name} onChange={handleChange}
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none transition" />
            </div>
            <div>
              <label htmlFor="admin_last_name" className="block text-sm font-medium text-gray-700 mb-2">Admin last name</label>
              <input id="admin_last_name" name="admin_last_name" type="text" required value={form.admin_last_name} onChange={handleChange}
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none transition" />
            </div>
          </div>

          <div>
            <label htmlFor="admin_email" className="block text-sm font-medium text-gray-700 mb-2">Admin email</label>
            <input id="admin_email" name="admin_email" type="email" required value={form.admin_email} onChange={handleChange}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none transition" placeholder="you@company.com" />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <PasswordInput
              id="admin_password"
              name="admin_password"
              label="Password"
              value={form.admin_password}
              onChange={handleChange}
              placeholder="At least 8 characters"
              required
              minLength={8}
              autoComplete="new-password"
            />

            <PasswordInput
              id="confirmPassword"
              name="confirmPassword"
              label="Confirm password"
              value={form.confirmPassword}
              onChange={handleChange}
              placeholder="Re-enter your password"
              required
              minLength={8}
              autoComplete="new-password"
            />
          </div>

          <button type="submit" disabled={loading}
            className="w-full bg-blue-600 text-white py-3 rounded-lg font-semibold hover:bg-blue-700 focus:ring-4 focus:ring-blue-300 transition disabled:opacity-50 disabled:cursor-not-allowed">
            {loading ? 'Creating company...' : `Create ${selectedPlan.name} workspace`}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-gray-600">
          Already have an account?{' '}
          <Link to="/login" className="text-blue-600 font-semibold hover:text-blue-700">Log in</Link>
        </p>
      </div>
    </div>
  );
}

export default RegisterCompany;
