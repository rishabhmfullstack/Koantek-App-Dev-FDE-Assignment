import { useState, type ReactNode } from "react";
import {
  Link,
  NavLink,
  Route,
  Routes,
  useNavigate,
  useParams,
} from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import {
  LayoutDashboard,
  Users,
  UserRound,
  Briefcase,
  Tags,
  Sparkles,
  MessagesSquare,
  ArrowUpRight,
  Menu,
  Network,
} from "lucide-react";
import { api, body } from "./api";
import type {
  Consultant,
  Skill,
  Project,
  Page,
  Match,
  Collaboration,
  Dashboard as DashboardData,
} from "./types";
import { Button } from "./components/button";

const levels = ["Beginner", "Intermediate", "Advanced", "Expert"];
function useData<T>(path: string) {
  return useQuery({ queryKey: [path], queryFn: () => api<T>(path) });
}
export function State({
  loading,
  error,
  empty,
  children,
}: {
  loading?: boolean;
  error?: Error | null;
  empty?: boolean;
  children: ReactNode;
}) {
  if (loading)
    return (
      <div role="status" className="panel animate-pulse">
        Loading workspace…
      </div>
    );
  if (error)
    return (
      <div role="alert" className="panel border-red-200 text-red-700">
        {error.message}
        <Button
          variant="outline"
          className="ml-4"
          onClick={() => window.location.reload()}
        >
          Retry
        </Button>
      </div>
    );
  if (empty)
    return (
      <div className="panel muted">
        No results yet. Update the filters or add your first record.
      </div>
    );
  return <>{children}</>;
}
function Heading({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1>{title}</h1>
        <p className="mt-2 text-slate-500">{subtitle}</p>
      </div>
      {children}
    </div>
  );
}
export function Status({ value }: { value: string }) {
  return (
    <span
      className={`badge ${value === "Pending" ? "bg-amber-50 text-amber-800" : value === "Declined" || value === "Cancelled" ? "bg-slate-100 text-slate-600" : ""}`}
    >
      {value}
    </span>
  );
}
function SkillPicker({
  skills,
  selected,
  onChange,
}: {
  skills: Skill[];
  selected: string[];
  onChange: (ids: string[]) => void;
}) {
  return (
    <fieldset>
      <legend className="mb-2 text-sm font-medium">Technical skills</legend>
      <div className="flex flex-wrap gap-2">
        {skills.map((s) => (
          <label
            key={s.id}
            className="flex-row items-center rounded-lg border bg-white px-3 py-2"
          >
            <input
              type="checkbox"
              checked={selected.includes(s.id)}
              onChange={(e) =>
                onChange(
                  e.target.checked
                    ? [...selected, s.id]
                    : selected.filter((id) => id !== s.id),
                )
              }
            />
            {s.name}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
function ConsultantCard({ c, match }: { c: Consultant; match?: Match }) {
  return (
    <article className="panel flex flex-col gap-4">
      <div className="flex items-start justify-between">
        <div className="flex h-11 w-11 items-center justify-center rounded-full bg-teal-50 font-semibold text-teal-900">
          {c.full_name
            .split(" ")
            .map((n) => n[0])
            .join("")}
        </div>
        {match ? (
          <span className="text-lg font-semibold text-teal-800">
            {match.score}% match
          </span>
        ) : (
          <span className="muted">
            {c.available ? "● Available" : "○ Busy"}
          </span>
        )}
      </div>
      <div>
        <Link
          to={"/consultants/" + c.id}
          className="font-semibold hover:text-teal-700"
        >
          {c.full_name}
        </Link>
        <p className="muted">{c.job_title}</p>
      </div>
      <p className="muted">
        {c.timezone} · {c.years_experience} years experience
      </p>
      <div className="flex flex-wrap gap-2">
        {c.skills.map((s) => (
          <span className="badge" key={s.skill_id}>
            {s.name} · {s.proficiency}
          </span>
        ))}
      </div>
      {match && <p className="muted">{match.explanation}</p>}
      <Link
        to={"/consultants/" + c.id}
        className="mt-auto flex items-center gap-2 text-sm font-medium text-teal-800"
      >
        View profile <ArrowUpRight size={16} />
      </Link>
    </article>
  );
}
function Dashboard() {
  const q = useData<DashboardData>("/dashboard/summary");
  return (
    <div className="section">
      <Heading
        title="Connect across engagements"
        subtitle="Find the right expertise. Share what you know."
      />
      <State loading={q.isPending} error={q.error}>
        {q.data && (
          <>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {[
                ["Consultants", q.data.total_consultants],
                ["Technical skills", q.data.total_skills],
                ["Active engagements", q.data.active_engagements],
                ["Your pending requests", q.data.pending_requests],
              ].map(([label, value]) => (
                <div className="panel" key={label}>
                  <p className="muted">{label}</p>
                  <p className="mt-3 text-3xl font-semibold">{value}</p>
                </div>
              ))}
            </div>
            <div className="flex items-center justify-between">
              <h2>People you could learn from</h2>
              <Link to="/matchmaker" className="text-sm text-teal-800">
                Explore matches →
              </Link>
            </div>
            <div className="grid gap-4 lg:grid-cols-3">
              {q.data.recommendations.map((m) => (
                <ConsultantCard
                  key={m.consultant.id}
                  c={m.consultant}
                  match={m}
                />
              ))}
            </div>
            <div className="grid gap-6 lg:grid-cols-2">
              <section className="panel">
                <h2 className="mb-4">Popular expertise</h2>
                {q.data.popular_skills.map((s) => (
                  <div
                    key={s.name}
                    className="flex justify-between border-b py-3 text-sm"
                  >
                    <span>{s.name}</span>
                    <span className="muted">{s.count} consultants</span>
                  </div>
                ))}
              </section>
              <section className="panel">
                <h2 className="mb-4">Recent collaboration</h2>
                <RequestList items={q.data.recent_activity} />
              </section>
            </div>
          </>
        )}
      </State>
    </div>
  );
}
function Directory() {
  const [filters, setFilters] = useState({
    q: "",
    skill: "",
    proficiency: "",
    domain: "",
    available: "",
    timezone: "",
  });
  const [page, setPage] = useState(1);
  const params = new URLSearchParams({
    ...Object.fromEntries(Object.entries(filters).filter(([, v]) => v)),
    page: String(page),
    page_size: "6",
  });
  const q = useData<Page<Consultant>>("/consultants?" + params);
  return (
    <div className="section">
      <Heading
        title="Consultant directory"
        subtitle="Discover expertise across teams and time zones."
      />
      <div className="panel grid gap-3 sm:grid-cols-3">
        {(["q", "skill", "domain", "timezone"] as const).map((k) => (
          <label key={k}>
            {
              {
                q: "Name",
                skill: "Skill",
                domain: "Domain",
                timezone: "Time zone",
              }[k]
            }
            <input
              value={filters[k]}
              onChange={(e) => {
                setFilters({ ...filters, [k]: e.target.value });
                setPage(1);
              }}
            />
          </label>
        ))}
        <label>
          Proficiency
          <select
            value={filters.proficiency}
            onChange={(e) => {
              setFilters({ ...filters, proficiency: e.target.value });
              setPage(1);
            }}
          >
            <option value="">All levels</option>
            {levels.map((l) => (
              <option key={l}>{l}</option>
            ))}
          </select>
        </label>
        <label>
          Availability
          <select
            value={filters.available}
            onChange={(e) => {
              setFilters({ ...filters, available: e.target.value });
              setPage(1);
            }}
          >
            <option value="">Everyone</option>
            <option value="true">Available</option>
            <option value="false">Busy</option>
          </select>
        </label>
      </div>
      <State loading={q.isPending} error={q.error} empty={q.data?.total === 0}>
        <p className="muted">{q.data?.total} consultants found</p>
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {q.data?.items.map((c) => (
            <ConsultantCard c={c} key={c.id} />
          ))}
        </div>
      </State>
      <Pagination
        page={page}
        total={q.data?.total || 0}
        size={6}
        setPage={setPage}
      />
    </div>
  );
}
function Pagination({
  page,
  total,
  size,
  setPage,
}: {
  page: number;
  total: number;
  size: number;
  setPage: (p: number) => void;
}) {
  return (
    <div className="flex items-center justify-end gap-4">
      <Button
        variant="outline"
        disabled={page === 1}
        onClick={() => setPage(page - 1)}
      >
        Previous
      </Button>
      <span className="muted">
        Page {page} of {Math.max(1, Math.ceil(total / size))}
      </span>
      <Button
        variant="outline"
        disabled={page * size >= total}
        onClick={() => setPage(page + 1)}
      >
        Next
      </Button>
    </div>
  );
}
const profileSchema = z.object({
  full_name: z.string().trim().min(2).max(120),
  email: z.string().email(),
  job_title: z.string().trim().min(2).max(120),
  summary: z.string().max(4000),
  years_experience: z.number().int().min(0).max(70),
  timezone: z.string().min(1),
  available: z.boolean(),
});
type ProfileValues = z.infer<typeof profileSchema>;
function ProfileForm({ user }: { user: Consultant }) {
  const qc = useQueryClient();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ProfileValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: user,
  });
  const mutation = useMutation({
    mutationFn: (v: ProfileValues) =>
      api("/consultants/" + user.id, body("PATCH", v)),
    onSuccess: () => {
      toast.success("Profile saved");
      void qc.invalidateQueries();
    },
    onError: (e: Error) => toast.error(e.message),
  });
  return (
    <form
      className="panel section"
      onSubmit={handleSubmit((v) => mutation.mutate(v))}
    >
      <div className="grid-form">
        {(
          [
            "full_name",
            "email",
            "job_title",
            "years_experience",
            "timezone",
          ] as const
        ).map((k) => (
          <label key={k}>
            {
              {
                full_name: "Full name",
                email: "Professional email",
                job_title: "Job title",
                years_experience: "Years of experience",
                timezone: "Time zone",
              }[k]
            }
            <input
              {...register(
                k,
                k === "years_experience" ? { valueAsNumber: true } : {},
              )}
              readOnly={k === "email"}
              type={k === "years_experience" ? "number" : "text"}
            />
            {errors[k] && (
              <span role="alert" className="text-red-700">
                {errors[k]?.message}
              </span>
            )}
          </label>
        ))}
      </div>
      <label>
        Professional summary
        <textarea {...register("summary")} />
        {errors.summary && <span role="alert">{errors.summary.message}</span>}
      </label>
      <label className="flex-row items-center">
        <input type="checkbox" {...register("available")} />
        Available for knowledge sharing
      </label>
      <div>
        <Button disabled={mutation.isPending}>Save profile</Button>
      </div>
    </form>
  );
}
function Expertise({ user }: { user: Consultant }) {
  const q = useData<Skill[]>("/skills");
  const qc = useQueryClient();
  const [items, setItems] = useState(
    user.skills.map((s) => ({
      skill_id: s.skill_id,
      proficiency: s.proficiency,
    })),
  );
  const mutation = useMutation({
    mutationFn: () =>
      api("/consultants/" + user.id + "/skills", body("PUT", items)),
    onSuccess: () => {
      toast.success("Expertise saved");
      void qc.invalidateQueries();
    },
    onError: (e: Error) => toast.error(e.message),
  });
  return (
    <section className="panel section">
      <h2>Your technical expertise</h2>
      <State loading={q.isPending} error={q.error}>
        <SkillPicker
          skills={q.data || []}
          selected={items.map((s) => s.skill_id)}
          onChange={(ids) =>
            setItems(
              ids.map(
                (id) =>
                  items.find((s) => s.skill_id === id) || {
                    skill_id: id,
                    proficiency: "Intermediate",
                  },
              ),
            )
          }
        />
        {items.map((s) => (
          <label
            key={s.skill_id}
            className="sm:flex-row sm:items-center sm:justify-between"
          >
            {q.data?.find((v) => v.id === s.skill_id)?.name}
            <select
              aria-label={
                "Proficiency for " +
                q.data?.find((v) => v.id === s.skill_id)?.name
              }
              value={s.proficiency}
              onChange={(e) =>
                setItems(
                  items.map((v) =>
                    v.skill_id === s.skill_id
                      ? { ...v, proficiency: e.target.value }
                      : v,
                  ),
                )
              }
            >
              {levels.map((l) => (
                <option key={l}>{l}</option>
              ))}
            </select>
          </label>
        ))}
        <div>
          <Button
            disabled={mutation.isPending}
            onClick={() => mutation.mutate()}
          >
            Save expertise
          </Button>
        </div>
      </State>
    </section>
  );
}
function MyProfile() {
  const q = useData<Consultant>("/me");
  return (
    <div className="section">
      <Heading
        title="My profile"
        subtitle="Help colleagues understand where you can make a difference."
      />
      <State loading={q.isPending} error={q.error}>
        {q.data && (
          <>
            <ProfileForm key={q.data.id} user={q.data} />
            <Expertise key={"skills" + q.data.id} user={q.data} />
            <section className="panel">
              <h2>Active engagements</h2>
              {q.data.projects
                .filter((p) => p.status === "Active")
                .map((p) => (
                  <p key={p.id} className="mt-2">
                    {p.name} · {p.domain}
                  </p>
                ))}
              <Link to="/projects" className="mt-4 inline-block text-teal-800">
                Manage engagements →
              </Link>
            </section>
          </>
        )}
      </State>
    </div>
  );
}
const projectSchema = z.object({
  name: z.string().trim().min(2).max(160),
  domain: z.string().trim().min(2).max(80),
  description: z.string().max(4000),
  status: z.enum(["Active", "Completed", "On Hold"]),
  timezone: z.string().min(1),
  assistance: z.string().max(4000),
});
type ProjectValues = z.infer<typeof projectSchema>;
function ProjectForm({
  project,
  onDone,
}: {
  project?: Project;
  onDone: () => void;
}) {
  const skills = useData<Skill[]>("/skills");
  const qc = useQueryClient();
  const [ids, setIds] = useState(project?.skills.map((s) => s.id) || []);
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ProjectValues>({
    resolver: zodResolver(projectSchema),
    defaultValues: project
      ? { ...project, status: project.status as ProjectValues["status"] }
      : { status: "Active", timezone: "UTC", description: "", assistance: "" },
  });
  const mutation = useMutation({
    mutationFn: (v: ProjectValues) =>
      api(
        "/projects" + (project ? "/" + project.id : ""),
        body(project ? "PATCH" : "POST", { ...v, skill_ids: ids }),
      ),
    onSuccess: () => {
      toast.success("Project saved");
      void qc.invalidateQueries();
      onDone();
    },
    onError: (e: Error) => toast.error(e.message),
  });
  return (
    <form
      className="panel section"
      onSubmit={handleSubmit((v) => mutation.mutate(v))}
    >
      <h2>{project ? "Edit engagement" : "Register engagement"}</h2>
      <p className="muted">
        Use fictional or non-confidential context. Do not include client names
        or sensitive data.
      </p>
      <div className="grid-form">
        {(["name", "domain", "timezone"] as const).map((k) => (
          <label key={k}>
            {
              {
                name: "Project name",
                domain: "Industry / domain",
                timezone: "Project time zone",
              }[k]
            }
            <input {...register(k)} />
            {errors[k] && (
              <span role="alert" className="text-red-700">
                {errors[k]?.message}
              </span>
            )}
          </label>
        ))}
        <label>
          Engagement status
          <select {...register("status")}>
            <option>Active</option>
            <option>Completed</option>
            <option>On Hold</option>
          </select>
        </label>
      </div>
      <label>
        Project description
        <textarea {...register("description")} />
      </label>
      <label>
        Assistance needed
        <textarea {...register("assistance")} />
      </label>
      <SkillPicker
        skills={skills.data || []}
        selected={ids}
        onChange={setIds}
      />
      <div className="flex gap-3">
        <Button disabled={mutation.isPending}>Save project</Button>
        <Button type="button" variant="outline" onClick={onDone}>
          Close
        </Button>
      </div>
    </form>
  );
}
function Projects() {
  const [page, setPage] = useState(1);
  const q = useData<Page<Project>>("/projects?page=" + page);
  const me = useData<Consultant>("/me");
  const [edit, setEdit] = useState<Project | "new" | null>(null);
  return (
    <div className="section">
      <Heading
        title="Engagements"
        subtitle="Share project context and discover common challenges."
      >
        <Button onClick={() => setEdit("new")}>Register project</Button>
      </Heading>
      {edit && (
        <ProjectForm
          key={edit === "new" ? "new" : edit.id}
          project={edit === "new" ? undefined : edit}
          onDone={() => setEdit(null)}
        />
      )}
      <State loading={q.isPending} error={q.error} empty={q.data?.total === 0}>
        <div className="grid gap-4 lg:grid-cols-2">
          {q.data?.items.map((p) => (
            <article className="panel section" key={p.id}>
              <div className="flex justify-between">
                <h2>{p.name}</h2>
                <Status value={p.status} />
              </div>
              <p className="muted">
                {p.domain} · {p.timezone}
              </p>
              <p>{p.description}</p>
              <p className="text-sm">
                <strong>Seeking help:</strong>{" "}
                {p.assistance || "No current assistance needs"}
              </p>
              <div className="flex flex-wrap gap-2">
                {p.skills.map((s) => (
                  <span className="badge" key={s.id}>
                    {s.name}
                  </span>
                ))}
              </div>
              {p.owner_id === me.data?.id && (
                <Button variant="outline" onClick={() => setEdit(p)}>
                  Edit project
                </Button>
              )}
            </article>
          ))}
        </div>
      </State>
      <Pagination
        page={page}
        total={q.data?.total || 0}
        size={20}
        setPage={setPage}
      />
    </div>
  );
}
function Skills() {
  const q = useData<Skill[]>("/skills");
  const me = useData<Consultant>("/me");
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const mutation = useMutation({
    mutationFn: () => api("/skills", body("POST", { name })),
    onSuccess: () => {
      setName("");
      toast.success("Skill added");
      void qc.invalidateQueries();
    },
    onError: (e: Error) => toast.error(e.message),
  });
  return (
    <div className="section">
      <Heading
        title="Skills & expertise"
        subtitle="Keep the shared skill catalog and your expertise up to date."
      />
      <form
        className="panel flex flex-wrap items-end gap-4"
        onSubmit={(e) => {
          e.preventDefault();
          mutation.mutate();
        }}
      >
        <label>
          New technical skill
          <input
            required
            maxLength={80}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </label>
        <Button disabled={mutation.isPending}>Add skill</Button>
      </form>
      <State loading={q.isPending || me.isPending} error={q.error || me.error}>
        {me.data && <Expertise key={me.data.id} user={me.data} />}
      </State>
    </div>
  );
}
function Matchmaker() {
  const skills = useData<Skill[]>("/skills");
  const [ids, setIds] = useState<string[]>([]);
  const [domain, setDomain] = useState("");
  const [timezone, setTimezone] = useState("");
  const mutation = useMutation({
    mutationFn: () =>
      api<Match[]>(
        "/matches",
        body("POST", {
          skill_ids: ids,
          ...(domain ? { domain } : {}),
          ...(timezone ? { timezone } : {}),
        }),
      ),
  });
  return (
    <div className="section">
      <Heading
        title="Skill matchmaker"
        subtitle="Explainable recommendations, tailored to your collaboration needs."
      />
      <form
        className="panel section"
        onSubmit={(e) => {
          e.preventDefault();
          mutation.mutate();
        }}
      >
        <State loading={skills.isPending} error={skills.error}>
          <SkillPicker
            skills={skills.data || []}
            selected={ids}
            onChange={setIds}
          />
        </State>
        <div className="grid-form">
          <label>
            Preferred domain
            <input value={domain} onChange={(e) => setDomain(e.target.value)} />
          </label>
          <label>
            Preferred time zone
            <input
              placeholder="Defaults to your profile"
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
            />
          </label>
        </div>
        <p className="muted">
          Skill overlap 50% · Proficiency 20% · Availability 15% · Time zone 10%
          · Domain 5%. Empty skill selection uses your profile skills.
        </p>
        <div>
          <Button disabled={mutation.isPending}>Find matches</Button>
        </div>
      </form>
      {mutation.isIdle ? (
        <p className="muted">Choose skills and find your next collaborator.</p>
      ) : (
        <State
          loading={mutation.isPending}
          error={mutation.error}
          empty={mutation.data?.length === 0}
        >
          <div className="grid gap-4 lg:grid-cols-2">
            {mutation.data?.map((m) => (
              <ConsultantCard
                key={m.consultant.id}
                c={m.consultant}
                match={m}
              />
            ))}
          </div>
        </State>
      )}
    </div>
  );
}
const requestSchema = z.object({
  title: z.string().trim().min(3).max(160),
  description: z.string().trim().min(10).max(4000),
  request_type: z.enum([
    "Knowledge Sharing",
    "Technical Review",
    "Architecture Discussion",
    "Troubleshooting Assistance",
  ]),
  priority: z.enum(["Low", "Normal", "High"]),
  preferred_date: z.string(),
});
type RequestValues = z.infer<typeof requestSchema>;
function RequestForm({ recipient }: { recipient: Consultant }) {
  const skills = useData<Skill[]>("/skills");
  const [ids, setIds] = useState<string[]>([]);
  const nav = useNavigate();
  const qc = useQueryClient();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RequestValues>({
    resolver: zodResolver(requestSchema),
    defaultValues: {
      request_type: "Knowledge Sharing",
      priority: "Normal",
      preferred_date: "",
    },
  });
  const mutation = useMutation({
    mutationFn: (v: RequestValues) =>
      api<Collaboration>(
        "/requests",
        body("POST", {
          ...v,
          recipient_id: recipient.id,
          preferred_date: v.preferred_date
            ? new Date(v.preferred_date).toISOString()
            : null,
          skill_ids: ids,
        }),
      ),
    onSuccess: (r) => {
      toast.success("Request sent");
      void qc.invalidateQueries();
      nav("/requests/" + r.id);
    },
    onError: (e: Error) => toast.error(e.message),
  });
  return (
    <form
      className="panel section"
      onSubmit={handleSubmit((v) => mutation.mutate(v))}
    >
      <h2>Collaborate with {recipient.full_name}</h2>
      <label>
        Request title
        <input {...register("title")} />
        {errors.title && (
          <span role="alert" className="text-red-700">
            {errors.title.message}
          </span>
        )}
      </label>
      <label>
        Description
        <textarea {...register("description")} />
        {errors.description && (
          <span role="alert" className="text-red-700">
            {errors.description.message}
          </span>
        )}
      </label>
      <div className="grid-form">
        <label>
          Request type
          <select {...register("request_type")}>
            {[
              "Knowledge Sharing",
              "Technical Review",
              "Architecture Discussion",
              "Troubleshooting Assistance",
            ].map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </label>
        <label>
          Priority
          <select {...register("priority")}>
            <option>Low</option>
            <option>Normal</option>
            <option>High</option>
          </select>
        </label>
        <label>
          Preferred date or deadline
          <input type="datetime-local" {...register("preferred_date")} />
        </label>
      </div>
      <SkillPicker
        skills={skills.data || []}
        selected={ids}
        onChange={setIds}
      />
      <div>
        <Button disabled={mutation.isPending}>Send request</Button>
      </div>
    </form>
  );
}
function ConsultantDetails() {
  const { id } = useParams();
  const q = useData<Consultant>("/consultants/" + id);
  const me = useData<Consultant>("/me");
  return (
    <div className="section">
      <Link to="/consultants" className="text-sm text-teal-800">
        ← Consultant directory
      </Link>
      <State loading={q.isPending} error={q.error}>
        {q.data && (
          <>
            <Heading title={q.data.full_name} subtitle={q.data.job_title} />
            <section className="panel section">
              <p>{q.data.summary || "No professional summary yet."}</p>
              <p className="muted">
                {q.data.email} · {q.data.timezone} · {q.data.years_experience}{" "}
                years experience · {q.data.available ? "Available" : "Busy"}
              </p>
              <div className="flex flex-wrap gap-2">
                {q.data.skills.map((s) => (
                  <span key={s.skill_id} className="badge">
                    {s.name} · {s.proficiency}
                  </span>
                ))}
              </div>
              <h2>Engagement context</h2>
              {q.data.projects.map((p) => (
                <div key={p.id}>
                  <strong>{p.name}</strong>
                  <p className="muted">
                    {p.domain} · {p.status}
                  </p>
                  <p className="text-sm">{p.assistance}</p>
                </div>
              ))}
            </section>
            {q.data.id !== me.data?.id ? (
              <RequestForm recipient={q.data} />
            ) : (
              <Button asChild>
                <Link to="/profile">Edit my profile</Link>
              </Button>
            )}
          </>
        )}
      </State>
    </div>
  );
}
function RequestList({ items }: { items: Collaboration[] }) {
  if (!items.length)
    return <p className="muted">No collaboration requests yet.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <caption className="sr-only">Collaboration requests</caption>
        <thead className="border-b text-xs text-slate-500">
          <tr>
            <th scope="col" className="py-3 pr-4">
              Request / participants
            </th>
            <th scope="col" className="py-3 pr-4">
              Type
            </th>
            <th scope="col" className="py-3">
              Status
            </th>
          </tr>
        </thead>
        <tbody className="divide-y">
          {items.map((r) => (
            <tr key={r.id}>
              <td className="py-4 pr-4">
                <Link
                  to={"/requests/" + r.id}
                  className="font-medium text-teal-900 hover:underline"
                >
                  {r.title}
                </Link>
                <p className="muted">
                  {r.sender_name} → {r.recipient_name}
                </p>
              </td>
              <td className="py-4 pr-4 text-slate-500">{r.request_type}</td>
              <td className="py-4">
                <Status value={r.status} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Requests() {
  const [direction, setDirection] = useState("incoming");
  const [page, setPage] = useState(1);
  const q = useData<Page<Collaboration>>(
    "/requests/" + direction + "?page=" + page,
  );
  return (
    <div className="section">
      <Heading
        title="Collaboration requests"
        subtitle="Make knowledge sharing work across schedules."
      />
      <div className="flex gap-3">
        {["incoming", "outgoing"].map((d) => (
          <Button
            key={d}
            variant={d === direction ? "default" : "outline"}
            onClick={() => {
              setDirection(d);
              setPage(1);
            }}
          >
            {d === "incoming" ? "Incoming" : "Outgoing"}
          </Button>
        ))}
      </div>
      <State loading={q.isPending} error={q.error}>
        <section className="panel">
          <RequestList items={q.data?.items || []} />
        </section>
      </State>
      <Pagination
        page={page}
        total={q.data?.total || 0}
        size={20}
        setPage={setPage}
      />
    </div>
  );
}
function RequestDetails() {
  const { id } = useParams();
  const q = useData<Collaboration>("/requests/" + id);
  const me = useData<Consultant>("/me");
  const qc = useQueryClient();
  const mutation = useMutation({
    mutationFn: (status: string) =>
      api("/requests/" + id + "/status", body("PATCH", { status })),
    onSuccess: () => {
      toast.success("Request updated");
      void qc.invalidateQueries();
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const r = q.data;
  const [confirmation, setConfirmation] = useState("");
  const actions = r
    ? [
        ...(r.recipient_id === me.data?.id && r.status === "Pending"
          ? ["Accepted", "Declined"]
          : []),
        ...(r.recipient_id === me.data?.id && r.status === "Accepted"
          ? ["Completed"]
          : []),
        ...(["Pending", "Accepted"].includes(r.status) ? ["Cancelled"] : []),
      ]
    : [];
  return (
    <div className="section">
      <Link to="/requests" className="text-sm text-teal-800">
        ← Requests
      </Link>
      <State loading={q.isPending} error={q.error}>
        {r && (
          <>
            <Heading
              title={r.title}
              subtitle={`${r.sender_name} → ${r.recipient_name}`}
            >
              <Status value={r.status} />
            </Heading>
            <section className="panel section">
              <p className="whitespace-pre-wrap">{r.description}</p>
              <p className="muted">
                {r.request_type} · {r.priority} priority · Created{" "}
                {new Date(r.created_at).toLocaleString()}
              </p>
              {r.preferred_date && (
                <p>
                  Preferred date: {new Date(r.preferred_date).toLocaleString()}
                </p>
              )}
              <div className="flex flex-wrap gap-2">
                {r.skills.map((s) => (
                  <span key={s.id} className="badge">
                    {s.name}
                  </span>
                ))}
              </div>
              <div className="flex flex-wrap gap-3">
                {actions.map((a) => (
                  <Button
                    variant={
                      a === "Cancelled" || a === "Declined"
                        ? "outline"
                        : "default"
                    }
                    key={a}
                    disabled={mutation.isPending}
                    onClick={() => setConfirmation(a)}
                  >
                    {
                      {
                        Accepted: "Accept request",
                        Declined: "Decline request",
                        Completed: "Complete request",
                        Cancelled: "Cancel request",
                      }[a]
                    }
                  </Button>
                ))}
              </div>
            </section>
            <section className="panel">
              <h2>Request history</h2>
              <ol className="mt-4 space-y-4">
                {r.activity.map((a) => (
                  <li key={a.id} className="flex items-center gap-4">
                    <Status value={a.status} />
                    <span className="muted">
                      {a.actor_id === r.sender_id
                        ? r.sender_name
                        : r.recipient_name}{" "}
                      · {new Date(a.created_at).toLocaleString()}
                    </span>
                  </li>
                ))}
              </ol>
            </section>
          </>
        )}
      </State>
      {confirmation && (
        <div className="fixed inset-0 z-30 flex items-center justify-center bg-slate-900/40 p-4">
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="confirm-title"
            className="panel max-w-md"
          >
            <h2 id="confirm-title">Confirm request update</h2>
            <p className="my-4">Change status to {confirmation}?</p>
            <div className="flex gap-3">
              <Button
                autoFocus
                onClick={() => {
                  mutation.mutate(confirmation);
                  setConfirmation("");
                }}
              >
                Confirm
              </Button>
              <Button variant="outline" onClick={() => setConfirmation("")}>
                Go back
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
export default function App() {
  const q = useData<Consultant>("/me");
  const config = useData<{ development_auth: boolean }>("/config");
  const accounts = useQuery({
    queryKey: ["accounts"],
    queryFn: () => api<{ email: string; full_name: string }[]>("/dev/accounts"),
    enabled: config.data?.development_auth === true,
  });
  const [open, setOpen] = useState(false);
  const nav = [
    ["/", "Overview", LayoutDashboard],
    ["/consultants", "Consultant directory", Users],
    ["/matchmaker", "Skill matchmaker", Sparkles],
    ["/requests", "Collaboration", MessagesSquare],
    ["/projects", "Engagements", Briefcase],
    ["/skills", "Skills & expertise", Tags],
    ["/profile", "My profile", UserRound],
  ] as const;
  return (
    <div className="min-h-screen">
      <aside
        className={`${open ? "block" : "hidden"} fixed inset-y-0 left-0 z-20 w-64 border-r bg-white p-6 md:block`}
      >
        <Link
          to="/"
          className="flex items-center gap-3 text-2xl font-bold tracking-tight text-teal-900"
        >
          <Network size={30} />
          koantek<span className="sr-only">home</span>
        </Link>
        <p className="mb-10 mt-2 text-xs uppercase tracking-widest text-slate-400">
          Knowledge, connected
        </p>
        <nav className="space-y-2">
          {nav.map(([to, label, Icon]) => (
            <NavLink
              key={to}
              end={to === "/"}
              to={to}
              onClick={() => setOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-3 text-sm ${isActive ? "bg-teal-50 font-semibold text-teal-900" : "text-slate-500 hover:bg-slate-50"}`
              }
            >
              <Icon size={19} />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="absolute bottom-8 left-6 right-6 rounded-xl bg-slate-50 p-4 text-xs leading-relaxed text-slate-500">
          A shared space for expertise.
          <br />
          Use non-confidential project context.
        </div>
      </aside>
      <div className="md:ml-64">
        <header className="flex min-h-20 flex-wrap items-center justify-between gap-3 border-b bg-white px-5 py-4 lg:px-10">
          <div className="flex items-center gap-3">
            <button
              aria-label="Toggle navigation"
              className="md:hidden"
              onClick={() => setOpen(!open)}
            >
              <Menu />
            </button>
            <span className="text-sm font-medium text-slate-500">
              Skill & Knowledge Matchmaker
            </span>
          </div>
          {config.data?.development_auth ? (
            <label className="flex-row items-center text-xs text-slate-500">
              Demo account
              <select
                aria-label="Demo account"
                className="max-w-56 text-sm"
                value={
                  localStorage.getItem("dev-user") || "asha@demo.koantek.com"
                }
                onChange={(e) => {
                  localStorage.setItem("dev-user", e.target.value);
                  window.location.assign("/");
                }}
              >
                {accounts.data?.map((a) => (
                  <option key={a.email} value={a.email}>
                    {a.full_name}
                  </option>
                ))}
              </select>
            </label>
          ) : (
            <span className="text-sm">{q.data?.full_name}</span>
          )}
        </header>
        <main className="mx-auto max-w-[1600px] p-5 lg:p-10">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/consultants" element={<Directory />} />
            <Route path="/consultants/:id" element={<ConsultantDetails />} />
            <Route path="/profile" element={<MyProfile />} />
            <Route path="/projects" element={<Projects />} />
            <Route path="/skills" element={<Skills />} />
            <Route path="/matchmaker" element={<Matchmaker />} />
            <Route path="/requests" element={<Requests />} />
            <Route path="/requests/:id" element={<RequestDetails />} />
            <Route
              path="*"
              element={
                <div className="panel">
                  Page not found. <Link to="/">Return to overview</Link>
                </div>
              }
            />
          </Routes>
        </main>
      </div>
    </div>
  );
}
