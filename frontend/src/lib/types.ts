// ---------------------------------------------------------------------------
// EdgeCare frontend types - mirror backend/app/schemas (shared contracts)
// ---------------------------------------------------------------------------

export interface User {
  id: number;
  email: string;
  username: string;
  full_name: string;
  role: string;
  department?: string | null;
  title?: string | null;
  phone?: string | null;
  avatar_url?: string | null;
  is_active: boolean;
  last_login_at?: string | null;
  created_at: string;
  permissions: string[];
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

// ---- Dashboard ----
export interface KpiValue {
  label: string;
  value: number;
  unit?: string;
  delta_pct?: number | null;
  trend?: "up" | "down" | "neutral";
}

export interface DashboardSummary {
  patients_online: number;
  critical_patients: number;
  healthy_patients: number;
  edge_devices: number;
  offline_devices: number;
  avg_battery: number;
  hospital_occupancy: number;
  today_alerts: number;
  emergency_alerts: number;
  ai_accuracy: number;
  avg_inference_ms: number;
  cpu_usage: number;
  ram_usage: number;
  bandwidth_saved_mb: number;
  cloud_requests_saved: number;
  kpis: KpiValue[];
}

// ---- Patients ----
export interface PatientSummary {
  id: number;
  mrn: string;
  first_name: string;
  last_name: string;
  gender: string;
  age?: number | null;
  ward: string;
  room: string;
  bed: string;
  status: string;
  risk_score: number;
  photo_url?: string | null;
  admitted_at: string;
  primary_doctor_id?: number | null;
  nurse_id?: number | null;
}

export interface VitalsReading {
  id: number;
  patient_id: number;
  device_id?: string | null;
  hr?: number | null;
  spo2?: number | null;
  temperature?: number | null;
  respiration?: number | null;
  systolic?: number | null;
  diastolic?: number | null;
  stress_index?: number | null;
  ecg_hrv?: number | null;
  risk_score: number;
  anomaly: boolean;
  measured_at: string;
}

export interface PatientDetail extends PatientSummary {
  blood_type?: string | null;
  height_cm?: number | null;
  weight_kg?: number | null;
  allergies: string[];
  conditions: string[];
  medications: string[];
  notes?: string | null;
  discharged_at?: string | null;
  latest_vitals?: VitalsReading | null;
  device_count: number;
  open_alerts: number;
}

// ---- Devices ----
export interface EdgeDevice {
  id: number;
  device_id: string;
  name: string;
  device_type: string;
  hardware_model: string;
  firmware_version: string;
  ip_address?: string | null;
  location: string;
  battery_percent: number;
  battery_status: string;
  signal_strength: number;
  cpu_usage: number;
  memory_usage: number;
  temperature: number;
  power_mw: number;
  edge_status: string;
  is_connected: boolean;
  last_seen: string;
  mqtt_topic?: string | null;
  assigned_model_id?: number | null;
  patient_id?: number | null;
}

// ---- Alerts ----
export interface AlertEvent {
  id: number;
  alert_id: number;
  action: string;
  actor_id?: number | null;
  actor_name?: string | null;
  note?: string | null;
  created_at: string;
}

export interface Alert {
  id: number;
  patient_id: number;
  device_id?: string | null;
  alert_type: string;
  severity: string;
  status: string;
  source: string;
  message: string;
  recommended_action?: string | null;
  confidence: number;
  risk_score: number;
  assigned_to_id?: number | null;
  acknowledged_by_id?: number | null;
  acknowledged_at?: string | null;
  escalated_at?: string | null;
  resolved_by_id?: number | null;
  resolved_at?: string | null;
  resolution_note?: string | null;
  escalation_level: number;
  created_at: string;
  events: AlertEvent[];
}

// ---- ML Models ----
export interface EdgeModel {
  id: number;
  name: string;
  slug: string;
  version: string;
  framework: string;
  architecture: string;
  description?: string | null;
  input_shape: number[];
  input_channels: number;
  window_size: number;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  roc_auc: number;
  latency_ms: number;
  size_kb: number;
  params_millions: number;
  power_mw: number;
  memory_kb: number;
  status: string;
  deployed_at?: string | null;
  deployed_device_count: number;
  created_by?: number | null;
  created_at: string;
}

// ---- Inference ----
export interface InferenceLog {
  id: number;
  patient_id?: number | null;
  device_id?: string | null;
  model_id?: number | null;
  model_name?: string | null;
  anomaly_detected: boolean;
  anomaly_type?: string | null;
  confidence: number;
  risk_score: number;
  decision: string;
  latency_ms: number;
  cpu_usage: number;
  power_mw: number;
  memory_kb: number;
  edge_executed: boolean;
  created_at: string;
}

// ---- Analytics ----
export interface AlertTimelineRow {
  date: string;
  total: number;
  critical: number;
  high: number;
  medium: number;
  low: number;
}

export interface AnomalyDistributionRow {
  type: string;
  count: number;
}

export interface ModelAccuracyRow {
  name: string;
  architecture: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  roc_auc: number;
  latency_ms: number;
  size_kb: number;
}

export interface DeviceHealthRow {
  device_id: string;
  name: string;
  status: string;
  battery: number;
  cpu: number;
  memory: number;
  signal: number;
  last_seen: string;
}

export interface BandwidthRow {
  date: string;
  cloud_samples: number;
  edge_samples: number;
  bandwidth_saved_mb: number;
}

export interface OccupancyResponse {
  wards: Record<string, { occupied: number; critical: number; high_risk: number }>;
  total_beds: number;
}

// ---- Notifications ----
export interface Notification {
  id: number;
  user_id?: number | null;
  title: string;
  message: string;
  level: string;
  category: string;
  action_url?: string | null;
  read: boolean;
  read_at?: string | null;
  created_at: string;
}

// ---- Simulation ----
export interface Scenario {
  key: string;
  name: string;
  description: string;
}

export interface SimulationRun {
  id: number;
  scenario: string;
  name: string;
  status: string;
  patient_id?: number | null;
  device_id?: string | null;
  duration_s: number;
  params: Record<string, unknown>;
  result?: Record<string, unknown> | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_by?: number | null;
  created_at: string;
}

// ---- Settings ----
export interface SystemSettings {
  alert_auto_escalation: boolean;
  escalation_after_minutes: number;
  critical_alert_ttl_minutes: number;
  telemetry_interval_s: number;
  mqtt_enabled: boolean;
  inference_confidence_threshold: number;
  edge_upload_strategy: string;
  bandwidth_save_mode: boolean;
  retention_days_vitals: number;
  retention_days_alerts: number;
  twilio_enabled: boolean;
  sms_alert_threshold: string;
  email_alert_threshold: string;
}

// ---- WebSocket ----
export interface WsMessage {
  event: string;
  data: unknown;
}
