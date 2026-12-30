import { Link, Navigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';

function Landing() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-gray-600">Loading...</div>
      </div>
    );
  }

  if (user) {
    if (user.must_change_password) {
      return <Navigate to="/change-password" replace />;
    }
    const destination = user.role === 'employee' ? '/dashboard' : '/manager/dashboard';
    return <Navigate to={destination} replace />;
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-600 via-blue-500 to-purple-600 text-white">
      <div className="max-w-6xl mx-auto px-6 py-6 flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <div className="w-10 h-10 bg-white/15 rounded-xl flex items-center justify-center font-bold">
            S+
          </div>
          <span className="text-2xl font-bold tracking-tight">SkillPlus</span>
        </div>
        <div className="flex items-center space-x-3">
          <Link
            to="/login"
            className="px-4 py-2 rounded-lg font-semibold text-white/90 hover:text-white hover:bg-white/10 transition"
          >
            Log in
          </Link>
          <Link
            to="/register-company"
            className="px-4 py-2 rounded-lg font-semibold bg-white text-blue-700 hover:bg-blue-50 transition"
          >
            Register company
          </Link>
        </div>
      </div>

      <main className="max-w-6xl mx-auto px-6 pt-10 pb-20 grid lg:grid-cols-2 gap-12 items-center">
        <div>
          <p className="inline-flex items-center px-3 py-1 rounded-full bg-white/15 text-sm font-medium mb-6">
            Training built for teams
          </p>
          <h1 className="text-4xl md:text-5xl font-bold leading-tight mb-6">
            Grow your team's skills, one lesson at a time.
          </h1>
          <p className="text-lg text-blue-50/90 mb-8 max-w-xl">
            SkillPlus helps companies create courses, onboard employees, and track learning
            progress in one simple workspace.
          </p>

          <div className="flex flex-col sm:flex-row gap-4">
            <Link
              to="/register-company"
              className="inline-flex items-center justify-center px-6 py-3 rounded-lg bg-white text-blue-700 font-semibold hover:bg-blue-50 transition shadow-lg"
            >
              Register your company
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center justify-center px-6 py-3 rounded-lg border border-white/40 text-white font-semibold hover:bg-white/10 transition"
            >
              Log in
            </Link>
          </div>

          <p className="mt-6 text-sm text-blue-100/90">
            Employees are invited by their company admin and sign in with the credentials provided.
          </p>
        </div>

        <div className="bg-white/10 backdrop-blur-sm border border-white/20 rounded-2xl p-6 shadow-2xl">
          <div className="bg-white rounded-xl p-6 text-gray-800">
            <div className="flex items-center justify-between mb-5">
              <div>
                <p className="text-sm text-gray-500">Team progress</p>
                <p className="text-2xl font-bold text-gray-900">Learning overview</p>
              </div>
              <span className="px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm font-semibold">
                Live
              </span>
            </div>

            <div className="space-y-4">
              {[
                { title: 'New hire onboarding', value: 82 },
                { title: 'Workplace safety', value: 64 },
                { title: 'Product knowledge', value: 45 },
              ].map((item) => (
                <div key={item.title}>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="font-medium text-gray-700">{item.title}</span>
                    <span className="text-gray-500">{item.value}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2.5">
                    <div
                      className="bg-blue-600 h-2.5 rounded-full"
                      style={{ width: `${item.value}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-6 grid grid-cols-3 gap-3 text-center">
              <div className="bg-gray-50 rounded-lg p-3">
                <p className="text-xl font-bold text-gray-900">📚</p>
                <p className="text-xs text-gray-500 mt-1">Courses</p>
              </div>
              <div className="bg-gray-50 rounded-lg p-3">
                <p className="text-xl font-bold text-gray-900">👥</p>
                <p className="text-xs text-gray-500 mt-1">Teams</p>
              </div>
              <div className="bg-gray-50 rounded-lg p-3">
                <p className="text-xl font-bold text-gray-900">📈</p>
                <p className="text-xs text-gray-500 mt-1">Progress</p>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default Landing;
