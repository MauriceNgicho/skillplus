// Mirrors SUBSCRIPTION_PLANS in backend/app/constants.py.
// Backend validates the plan key and applies max_users on signup.
export const CURRENCY = 'USD';
export const BILLING_PERIOD = 'month';

export const PLANS = [
  {
    key: 'basic',
    name: 'Starter',
    priceMonthlyUsd: 0,
    maxUsers: 20,
    tagline: 'For small teams getting started',
    features: [
      'Up to 20 team members',
      'Course creation',
      'Progress tracking',
      'Email support',
    ],
  },
  {
    key: 'pro',
    name: 'Growth',
    priceMonthlyUsd: 29,
    maxUsers: 100,
    tagline: 'For growing companies',
    popular: true,
    features: [
      'Up to 100 team members',
      'Everything in Starter',
      'Manager & admin roles',
      'Priority support',
    ],
  },
  {
    key: 'business',
    name: 'Business',
    priceMonthlyUsd: 79,
    maxUsers: 500,
    tagline: 'For larger organizations',
    features: [
      'Up to 500 team members',
      'Everything in Growth',
      'Advanced onboarding',
      'Dedicated support',
    ],
  },
];

export const DEFAULT_PLAN_KEY = 'basic';

export const getPlan = (key) =>
  PLANS.find((plan) => plan.key === key) || PLANS[0];

export const formatPlanPrice = (plan) =>
  plan.priceMonthlyUsd === 0 ? 'Free' : `$${plan.priceMonthlyUsd}`;
