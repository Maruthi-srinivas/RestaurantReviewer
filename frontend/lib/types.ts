export type Restaurant = {
  id: string;
  name: string;
  slug: string;
  tagline: string | null;
  business_phone: string;
  whatsapp_account_id: string | null;
  whatsapp_phone_number_id: string | null;
  whatsapp_connected: boolean;
  logo_url: string | null;
  primary_color: string;
  secondary_color: string;
  font_choice: string | null;
  timezone: string;
  high_spender_threshold: number;
  quiet_hours_start: string | null;
  quiet_hours_end: string | null;
};

export type User = {
  id: string;
  email: string;
  role: string;
  restaurant_id: string;
};

export type Me = { user: User; restaurant: Restaurant };

export type CampaignAnalytics = {
  id: string;
  name: string;
  rule_type: string;
  sent: number;
  delivered: number;
  read: number;
  redeemed: number;
  redemption_rate: number;
  attributed_revenue: number;
};

export type AnalyticsSeriesPoint = {
  date: string;
  sent: number;
  redeemed: number;
};

export type Analytics = {
  customer_count: number;
  active_customers: number;
  inactive_customers: number;
  repeat_customers: number;
  campaigns_sent: number;
  coupons_redeemed: number;
  attributed_revenue: number;
  redemption_rate: number;
  campaigns: CampaignAnalytics[];
  series: AnalyticsSeriesPoint[];
};

export type Customer = {
  id: string;
  name: string;
  phone: string;
  birthday: string | null;
  favorite_dish: string | null;
  source: string;
  consent: boolean;
  created_at: string;
  visit_count: number;
  total_spend: number;
  last_visit: string | null;
};

export type Visit = {
  id: string;
  visit_date: string;
  amount: number;
  items: string[] | Record<string, unknown> | null;
};

export type CustomerDetail = Customer & { visits: Visit[] };

export type Campaign = {
  id: string;
  name: string;
  offer: string;
  rule_type: string;
  template_name: string | null;
  config: Record<string, unknown>;
  is_active: boolean;
  sent_count: number;
  redeemed_count: number;
};

export type CampaignRun = {
  id: string;
  trigger: string;
  sent: number;
  skipped: number;
  failed: number;
  started_at: string;
  finished_at: string | null;
};

export type CampaignRunResult = {
  sent: number;
  skipped: number;
  failed: number;
  quiet_hours: boolean;
};

export type CampaignMessage = {
  id: string;
  status: string;
  provider: string;
  created_at: string;
  customer_name: string;
  campaign_name: string;
  offer: string;
  delivered_at: string | null;
  read_at: string | null;
  error_message: string | null;
};

export type Coupon = {
  id: string;
  code: string;
  offer: string;
  customer_name: string;
  customer_phone: string;
  expires_at: string;
  redeemed_at: string | null;
  already_redeemed: boolean;
  status: string | null;
  campaign_name: string | null;
};

export type ImportJob = {
  id: string;
  filename: string;
  status: string;
  stats: {
    created?: number;
    updated?: number;
    visits_added?: number;
    errors?: number;
    error?: string;
  } | null;
  created_at: string;
  finished_at: string | null;
};

export type PublicRestaurant = {
  name: string;
  slug: string;
  tagline: string | null;
  logo_url: string | null;
  primary_color: string;
  secondary_color: string;
  font_choice: string | null;
};
