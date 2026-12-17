export type Skill = { id: string; name: string };
export type Expertise = { skill_id: string; name: string; proficiency: string };
export type Project = {
  id: string;
  owner_id: string;
  name: string;
  domain: string;
  description: string;
  status: string;
  timezone: string;
  assistance: string;
  skills: Skill[];
};
export type Consultant = {
  id: string;
  full_name: string;
  email: string;
  job_title: string;
  summary: string;
  years_experience: number;
  timezone: string;
  available: boolean;
  skills: Expertise[];
  projects: Project[];
};
export type Match = {
  consultant: Consultant;
  score: number;
  explanation: string;
  matching_skill_ids: string[];
};
export type Activity = {
  id: string;
  actor_id: string;
  status: string;
  created_at: string;
};
export type Collaboration = {
  id: string;
  sender_id: string;
  recipient_id: string;
  sender_name: string;
  recipient_name: string;
  title: string;
  description: string;
  request_type: string;
  priority: string;
  preferred_date: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  skills: Skill[];
  activity: Activity[];
};
export type Page<T> = {
  items: T[];
  total: number;
  page: number;
  page_size: number;
};
export type Dashboard = {
  total_consultants: number;
  total_skills: number;
  active_engagements: number;
  pending_requests: number;
  popular_skills: { name: string; count: number }[];
  recommendations: Match[];
  recent_activity: Collaboration[];
};
