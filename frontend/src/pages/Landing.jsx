import { Link, Navigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { BILLING_PERIOD, CURRENCY, PLANS, formatPlanPrice } from '../constants/plans';

const FEATURES = [
  {
    icon: '📚',
    title: 'Build your courses',
    description: 'Create lessons, upload videos and documents, and keep all training in one place.',
  },
  {
    icon: '👥',
    title: 'Onboard your team',
    description: 'Admins create accounts and share one-time credentials with employees and managers.',
  },
  {
    icon: '📈',
    title: 'Track progress',
    description: 'See course enrollments and completion across your company at a glance.',
  },
];

const STEPS = [
  {
    title: 'Register your company',
    description: 'Choose a plan, pick a subdomain, and create your first admin account.',
  },
  {
    title: 'Add your team',
    description: 'Create employee and manager accounts with secure temporary passwords.',
  },
  {
    title: 'Start learning',
    description: 'Publish courses and follow your team’s progress from the dashboard.',
  },
];

function CheckIcon() {
  return (
    <svg className="h-5 w-5 text-green-600 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden="true">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
    </svg>
  );
}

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
    <div className="min-h-screen bg-white text-gray-900">
      {/* Header + Hero */}
      <div className="relative overflow-hidden bg-gradient-to-br from-blue-700 via-blue-600 to-purple-700 text-white">
        <div className="pointer-events-none absolute -top-24 -right-24 w-96 h-96 rounded-full bg-white/10 blur-3xl" aria-hidden="true" />
        <div className="pointer-events-none absolute -bottom-32 -left-20 w-96 h-96 rounded-full bg-purple-300/20 blur-3xl" aria-hidden="true" />

        <header className="relative max-w-6xl mx-auto px-6 py-6 flex items-center justify-between">
          <Link to="/" className="flex items-center space-x-2" aria-label="SkillPlus home">
            <div className="w-10 h-10 bg-white/15 rounded-xl flex items-center justify-center font-bold">
              S+
            </div>
            <span className="text-2xl font-bold tracking-tight">SkillPlus</span>
          </Link>
          <nav className="flex items-center space-x-3" aria-label="Main navigation">
            <a
              href="#plans"
              className="hidden sm:inline-block px-3 py-2 rounded-lg font-semibold text-white/90 hover:text-white hover:bg-white/10 transition"
            >
              Pricing
            </a>
            <Link
              to="/login"
              className="px-4 py-2 rounded-lg font-semibold text-white/90 hover:text-white hover:bg-white/10 transition"
            >
              Log in
            </Link>
            <Link
              to="/register-company"
              className="px-4 py-2 rounded-lg font-semibold bg-white text-blue-700 hover:bg-blue-50 transition shadow-sm"
            >
              Register company
            </Link>
          </nav>
        </header>

        <main className="relative max-w-6xl mx-auto px-6 pt-10 pb-24 grid lg:grid-cols-2 gap-12 items-center">
          <div>
            <p className="inline-flex items-center px-3 py-1 rounded-full bg-white/15 text-sm font-medium mb-6">
              Training built for teams
            </p>
            <h1 className="text-4xl md:text-5xl font-bold leading-tight mb-6">
              Grow your team&apos;s skills, one lesson at a time.
            </h1>
            <p className="text-lg text-blue-50/90 mb-8 max-w-xl leading-relaxed">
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
              Employees are created by their company admin and sign in with the credentials provided.
            </p>
          </div>

          {/* Product preview */}
          <div className="bg-white/10 backdrop-blur-sm border border-white/20 rounded-2xl p-4 shadow-2xl">
            <div className="bg-white rounded-xl p-6 text-gray-800">
              <div className="flex items-center justify-between mb-5">
                <div>
                  <p className="text-sm text-gray-500">Team progress</p>
                  <p className="text-2xl font-bold text-gray-900">Learning overview</p>
                </div>
                <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm font-semibold">
                  <span className="w-2 h-2 rounded-full bg-green-500" aria-hidden="true" />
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
                    <div
                      className="w-full bg-gray-200 rounded-full h-2.5"
                      role="progressbar"
                      aria-label={item.title}
                      aria-valuenow={item.value}
                      aria-valuemin={0}
                      aria-valuemax={100}
                    >
                      <div
                        className="bg-blue-600 h-2.5 rounded-full"
                        style={{ width: `${item.value}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              <div className="mt-6 grid grid-cols-3 gap-3 text-center">
                {[
                  { icon: '📚', label: 'Courses' },
                  { icon: '👥', label: 'Teams' },
                  { icon: '📈', label: 'Progress' },
                ].map((tile) => (
                  <div key={tile.label} className="bg-gray-50 rounded-lg p-3">
                    <p className="text-xl" aria-hidden="true">{tile.icon}</p>
                    <p className="text-xs font-medium text-gray-600 mt-1">{tile.label}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </main>
      </div>

      {/* Features */}
      <section className="max-w-6xl mx-auto px-6 py-20" aria-labelledby="features-title">
        <div className="text-center mb-12">
          <p className="text-sm font-semibold uppercase tracking-wider text-blue-600 mb-2">Why SkillPlus</p>
          <h2 id="features-title" className="text-3xl font-bold text-gray-900">
            Everything your team needs to learn together
          </h2>
        </div>
        <div className="grid md:grid-cols-3 gap-6">
          {FEATURES.map((feature) => (
            <div key={feature.title} className="bg-gray-50 border border-gray-100 rounded-2xl p-6">
              <span className="text-3xl" aria-hidden="true">{feature.icon}</span>
              <h3 className="text-lg font-semibold text-gray-900 mt-4 mb-2">{feature.title}</h3>
              <p className="text-sm text-gray-600 leading-relaxed">{feature.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section className="bg-gray-50 border-y border-gray-100" aria-labelledby="steps-title">
        <div className="max-w-6xl mx-auto px-6 py-20">
          <div className="text-center mb-12">
            <p className="text-sm font-semibold uppercase tracking-wider text-blue-600 mb-2">Getting started</p>
            <h2 id="steps-title" className="text-3xl font-bold text-gray-900">Up and running in three steps</h2>
          </div>
          <div className="grid md:grid-cols-3 gap-6">
            {STEPS.map((step, index) => (
              <div key={step.title} className="relative bg-white rounded-2xl border border-gray-100 p-6 shadow-sm">
                <span className="inline-flex items-center justify-center w-10 h-10 rounded-full bg-blue-100 text-blue-700 font-bold">
                  {index + 1}
                </span>
                <h3 className="text-lg font-semibold text-gray-900 mt-4 mb-2">{step.title}</h3>
                <p className="text-sm text-gray-600 leading-relaxed">{step.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Plans & pricing */}
      <section id="plans" className="max-w-6xl mx-auto px-6 py-20" aria-labelledby="plans-title">
        <div className="text-center mb-12">
          <p className="text-sm font-semibold uppercase tracking-wider text-blue-600 mb-2">Pricing</p>
          <h2 id="plans-title" className="text-3xl font-bold text-gray-900">
            A plan that fits your team
          </h2>
          <p className="mt-3 text-gray-600 max-w-2xl mx-auto">
            Pick the plan you want when you register your company. Prices are per month in {CURRENCY}.
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-6 items-stretch">
          {PLANS.map((plan) => (
            <div
              key={plan.key}
              className={`relative flex flex-col rounded-2xl p-7 ${
                plan.popular
                  ? 'bg-blue-600 text-white shadow-xl ring-2 ring-blue-600 scale-[1.02]'
                  : 'bg-white text-gray-900 border border-gray-200 shadow-sm'
              }`}
            >
              {plan.popular && (
                <span className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-1 rounded-full bg-yellow-300 text-blue-900 text-xs font-bold uppercase tracking-wide">
                  Most popular
                </span>
              )}

              <div>
                <h3 className="text-xl font-bold">{plan.name}</h3>
                <p className={`text-sm mt-1 ${plan.popular ? 'text-blue-100' : 'text-gray-500'}`}>
                  {plan.tagline}
                </p>
              </div>

              <div className="mt-6 flex items-baseline gap-1">
                <span className="text-4xl font-bold tracking-tight">{formatPlanPrice(plan)}</span>
                {plan.priceMonthlyUsd > 0 && (
                  <span className={`text-sm ${plan.popular ? 'text-blue-100' : 'text-gray-500'}`}>
                    /{BILLING_PERIOD}
                  </span>
                )}
              </div>
              <p className={`text-sm mt-2 ${plan.popular ? 'text-blue-100' : 'text-gray-600'}`}>
                Up to {plan.maxUsers} team members
              </p>

              <ul className="mt-6 space-y-3 text-sm flex-1">
                {plan.features.map((feature) => (
                  <li key={feature} className="flex items-start gap-2">
                    {plan.popular ? (
                      <svg className="h-5 w-5 text-green-200 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden="true">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                    ) : (
                      <CheckIcon />
                    )}
                    <span className={plan.popular ? 'text-blue-50' : 'text-gray-700'}>{feature}</span>
                  </li>
                ))}
              </ul>

              <Link
                to={`/register-company?plan=${plan.key}`}
                className={`mt-8 inline-flex items-center justify-center px-5 py-3 rounded-lg font-semibold transition text-center ${
                  plan.popular
                    ? 'bg-white text-blue-700 hover:bg-blue-50 shadow-md'
                    : 'bg-blue-600 text-white hover:bg-blue-700'
                }`}
              >
                Choose {plan.name}
              </Link>
            </div>
          ))}
        </div>

        <p className="mt-8 text-center text-sm text-gray-500">
          No payment is collected during signup. Your selected plan is saved with your company workspace.
        </p>
      </section>

      <footer className="border-t border-gray-100 bg-gray-50">
        <div className="max-w-6xl mx-auto px-6 py-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-gray-500">
          <span className="font-semibold text-gray-700">SkillPlus</span>
          <span>Company training, made simple.</span>
        </div>
      </footer>
    </div>
  );
}

export default Landing;
