import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
const stages = ["Backlog", "Active", "Done"];
const demo = [
  {
    title: "Compare digit classifiers",
    stage: "Done",
    priority: "Normal",
    id: 1,
  },
  {
    title: "Check the latest earthquake feed",
    stage: "Active",
    priority: "High",
    id: 2,
  },
  { title: "Write release notes", stage: "Backlog", priority: "Low", id: 3 },
  {
    title: "Test mobile navigation",
    stage: "Backlog",
    priority: "Normal",
    id: 4,
  },
];
const local = location.hostname.endsWith("github.io");
function read(key, backup) {
  try {
    return JSON.parse(sessionStorage.getItem(key)) || backup;
  } catch {
    return backup;
  }
}
function App() {
  const [session, setSession] = useState(read("session", null)),
    [tasks, set] = useState(read("guest", demo)),
    [error, warn] = useState(""),
    [search, filter] = useState(""),
    [busy, wait] = useState(false),
    [register, mode] = useState(false);
  async function api(path, method = "GET", body) {
    const res = await fetch("api/" + path, {
      method,
      headers: {
        "Content-Type": "application/json",
        Authorization: session ? "Bearer " + session.token : "",
      },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) {
      if (res.status === 401 && session) {
        leave();
      }
      throw Error(
        typeof data.detail === "string" ? data.detail : "Check your input",
      );
    }
    return data;
  }
  function leave() {
    sessionStorage.removeItem("session");
    setSession(null);
    set(read("guest", demo));
    filter("");
  }
  async function perform(fn) {
    warn("");
    wait(true);
    try {
      await fn();
    } catch (e) {
      warn(e.message);
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    if (session) perform(async () => set(await api("tasks")));
  }, [session]);
  function save(next) {
    if (!session) sessionStorage.setItem("guest", JSON.stringify(next));
    set(next);
  }
  function add(e) {
    e.preventDefault();
    const form = e.currentTarget,
      data = Object.fromEntries(new FormData(form));
    data.title = data.title.trim();
    if (!data.title) return warn("Enter a task");
    data.stage = "Backlog";
    perform(async () => {
      const task = session
        ? await api("tasks", "POST", data)
        : { ...data, id: Date.now() };
      save([task, ...tasks]);
      form.reset();
      filter("");
    });
  }
  function change(task, patch) {
    perform(async () => {
      const { id, ...body } = task;
      if (patch) {
        const next = { ...body, ...patch };
        if (session) await api("tasks/" + id, "PUT", next);
        save(tasks.map((t) => (t.id === id ? { ...next, id } : t)));
      } else if (confirm("Delete this task?")) {
        if (session) await api("tasks/" + id, "DELETE");
        save(tasks.filter((t) => t.id !== id));
      }
    });
  }
  function auth(e) {
    e.preventDefault();
    const form = e.currentTarget;
    perform(async () => {
      const s = await api(
        "auth/" + (register ? "register" : "login"),
        "POST",
        Object.fromEntries(new FormData(form)),
      );
      sessionStorage.setItem("session", JSON.stringify(s));
      form.reset();
      set([]);
      filter("");
      setSession(s);
    });
  }
  const done = tasks.filter((t) => t.stage === "Done").length;
  return (
    <>
      <nav>
        <b>LaunchBoard</b>
        <div className="row">
          <a href="https://github.com/Srivats242/LaunchBoard">Source ↗</a>
          {session && (
            <button
              disabled={busy}
              onClick={() =>
                perform(async () => {
                  await api("logout", "POST");
                  leave();
                })
              }
            >
              Sign out
            </button>
          )}
        </div>
      </nav>
      <div className="tag">
        {session
          ? session.name + " / Personal workspace"
          : "Guest workspace / This tab only"}
      </div>
      <header>
        <h1>Release board</h1>
        <input
          type="search"
          style={{ maxWidth: 250 }}
          placeholder="Find a task"
          aria-label="Find a task"
          value={search}
          onChange={(e) => filter(e.target.value)}
        />
      </header>
      <small>
        {done} of {tasks.length} complete
      </small>
      <progress aria-label="Completion" value={done} max={tasks.length || 1} />
      <form onSubmit={add}>
        <input
          aria-label="Task title"
          required
          name="title"
          maxLength={120}
          placeholder="What needs doing?"
        />
        <select name="priority" aria-label="Priority" defaultValue="Normal">
          {["Low", "Normal", "High"].map((p) => (
            <option key={p}>{p}</option>
          ))}
        </select>
        <button disabled={busy} className="primary">
          + Add task
        </button>
      </form>
      <div role="alert">{error}</div>
      <div className="grid">
        {stages.map((stage) => {
          const rows = tasks.filter(
            (t) =>
              t.stage === stage &&
              t.title.toLowerCase().includes(search.toLowerCase()),
          );
          return (
            <section key={stage}>
              <h2>
                {stage} · {rows.length}
              </h2>
              {!rows.length && <small>No tasks here</small>}
              {rows.map((t) => (
                <article key={t.id}>
                  <div className="row">
                    <em className={t.priority}>{t.priority}</em>
                    <button
                      disabled={busy}
                      className="link"
                      onClick={() => {
                        const title = prompt("Edit task", t.title)?.trim();
                        if (title && title.length <= 120) change(t, { title });
                        else if (title) warn("Use up to 120 characters");
                      }}
                    >
                      Edit
                    </button>
                  </div>
                  <p>{t.title}</p>
                  <div className="row">
                    <select
                      aria-label={"Stage for " + t.title}
                      value={stage}
                      disabled={busy}
                      onChange={(e) => change(t, { stage: e.target.value })}
                    >
                      {stages.map((s) => (
                        <option key={s}>{s}</option>
                      ))}
                    </select>
                    <button disabled={busy} onClick={() => change(t, null)}>
                      Delete
                    </button>
                  </div>
                </article>
              ))}
            </section>
          );
        })}
      </div>
      {!session && !local && (
        <aside>
          <b>
            {register
              ? "Create a separate workspace"
              : "Sign in to your workspace"}
          </b>
          <p>
            Demo accounts may reset when the service restarts. Use fictional
            data and a unique demo password. Guest tasks stay in this tab.
          </p>
          <form onSubmit={auth}>
            <input
              name="name"
              required
              pattern="[A-Za-z0-9_\-]{3,32}"
              autoComplete="username"
              placeholder="Username"
              aria-label="Username"
            />
            <input
              type="password"
              name="password"
              autoComplete={register ? "new-password" : "current-password"}
              minLength={12}
              maxLength={128}
              required
              placeholder="Password (12+ characters)"
              aria-label="Password"
            />
            <button disabled={busy} className="primary">
              {register ? "Register" : "Sign in"}
            </button>
            <button
              type="button"
              className="link"
              onClick={() => mode(!register)}
            >
              {register ? "Use existing account" : "Create account"}
            </button>
          </form>
        </aside>
      )}
      <aside>
        <b>Project tools</b>
        <p>
          <a href="https://srivats242.github.io/QuakeLedger/">
            Explore earthquakes ↗
          </a>{" "}
          <a href="https://srivats242.github.io/InkScope/">
            Test digit recognition ↗
          </a>
        </p>
        {local && (
          <small>
            This preview saves tasks in the tab. The FastAPI edition supports
            accounts and database storage.
          </small>
        )}
      </aside>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
