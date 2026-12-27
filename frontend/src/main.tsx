import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Building2,
  Files,
  Search,
  Columns2,
  ClipboardCheck,
  History,
  Library,
  ChartColumn,
  Settings,
  ArrowUpRight,
  LayoutDashboard,
} from "lucide-react";
import "./styles.css";
const API = (import.meta as any).env.VITE_API_URL || "";
const nav = [
  "Overview",
  "Projects",
  "Documents",
  "AI search",
  "Compare",
  "RFIs",
  "Audit history",
  "Public explorer",
  "Evaluation",
  "Settings",
];
const icons = [
  LayoutDashboard,
  Building2,
  Files,
  Search,
  Columns2,
  ClipboardCheck,
  History,
  Library,
  ChartColumn,
  Settings,
];
type Item = Record<string, any>;
function App() {
  const [page, setPage] = useState(0),
    [data, D] = useState<Item>(),
    [projects, P] = useState<Item[]>([]),
    [message, M] = useState(""),
    [busy, B] = useState(false),
    [pid, I] = useState(sessionStorage.project || ""),
    [result, R] = useState<Item>(),
    [sources, S] = useState<Item[]>([]),
    [selected, T] = useState<Item[]>([]),
    [rfi, F] = useState<Item>(),
    [filter, Q] = useState(""),
    [catalog, C] = useState<Item[]>([]),
    [metrics, E] = useState<Item>({}),
    [status, H] = useState(""),
    [pair, W] = useState<Item>();
  const base = "/api/projects/" + pid;
  function go(i: number) {
    setPage(i);
    M("");
    Q("");
    S([]);
    H("");
    window.scrollTo(0, 0);
  }
  async function call(
    path: string,
    body?: any,
    method = body ? "POST" : "GET",
  ) {
    const file = body instanceof FormData;
    const res = await fetch(API + path, {
      method,
      headers: {
        Authorization: "Bearer " + (sessionStorage.token || ""),
        ...(file ? {} : { "Content-Type": "application/json" }),
      },
      body: file ? body : JSON.stringify(body),
    });
    if (!res.ok) {
      if (res.status === 401) {
        sessionStorage.clear();
        D(undefined);
      }
      const err = await res.json().catch(() => ({}));
      throw Error(
        typeof err.detail === "string"
          ? err.detail
          : "Check your inputs and try again.",
      );
    }
    if (path.endsWith(".pdf")) {
      const url = URL.createObjectURL(await res.blob());
      const a = document.createElement("a");
      a.href = url;
      a.download = rfi?.id + ".pdf";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
      return;
    }
    return res.json();
  }
  async function run(fn: () => Promise<any>) {
    B(true);
    M("");
    try {
      await fn();
    } catch (e) {
      M(String(e));
    } finally {
      B(false);
    }
  }
  async function load(id?: string, reset = false) {
    const list = await call("/api/projects");
    P(list);
    const next = id || list[0]?.id || "";
    if (reset) {
      R(undefined);
      F(undefined);
      T([]);
      W(undefined);
      go(next ? 0 : 1);
    }
    I(next);
    sessionStorage.project = next;
    D(next ? await call("/api/projects/" + next + "/summary") : {});
  }
  async function demo() {
    const d = await call("/api/demo", {});
    sessionStorage.token = d.token;
    await load(d.project, true);
  }
  useEffect(() => {
    run(async () => {
      C(await call("/api/catalog"));
      E(await call("/api/evaluation"));
      if (sessionStorage.token) await load(pid, true);
    });
  }, []);
  const docs: Item[] = data?.documents || [],
    findings: Item[] = data?.findings || [],
    rfis: Item[] = data?.rfis || [];
  const blocks = [
    "Indexed documents",
    "Evidence passages",
    "Potential discrepancies",
    "Awaiting review",
  ];
  const counts = [
    docs.filter((x) => x.status === "indexed").length,
    data?.passages,
    findings.filter((x) => x.conflict).length,
    rfis.filter((x) => x.status === "Review").length,
  ];
  const match = (x: string) => x.toLowerCase().includes(filter.toLowerCase());
  const searchBox = (
    <input
      aria-label="Filter"
      placeholder="Filter by name or reference…"
      value={filter}
      onChange={(e) => Q(e.target.value)}
    />
  );
  function excerpt(x: Item, open = true) {
    return (
      <article key={x.chunk_id}>
        <small>
          {x.file_name} · {x.revision}
        </small>
        <h3>
          {x.page_or_section} · {x.section}
        </h3>
        <blockquote>{x.excerpt}</blockquote>
        {open && (
          <button
            onClick={() =>
              run(async () => {
                const all = await call(base + "/documents/" + x.document_id);
                S(all.filter((v: Item) => v.chunk_id === x.chunk_id));
                if (!all.length)
                  M("Source removed. The RFI retains its evidence snapshot.");
              })
            }
          >
            Inspect source
          </button>
        )}
      </article>
    );
  }
  async function draft(e: Item[] = [], assisted = false) {
    const x = await call(base + "/rfis", {
      assisted,
      sources: e.map((v) => v.chunk_id),
    });
    await load(pid);
    F(x);
    go(5);
  }
  function comparison(x: Item) {
    return (
      <section key={x.evidence.map((e: Item) => e.chunk_id).join()}>
        <small>
          Scope check ·{" "}
          {x.scope_differences.join(", ") || "No explicit difference found"}
        </small>
        <h2>{x.classification}</h2>
        <div className="grid">{x.evidence.map((v: Item) => excerpt(v))}</div>
        <p>{x.uncertainty}</p>
        <button
          className="primary"
          onClick={() => run(() => draft(x.evidence))}
        >
          Draft RFI
        </button>{" "}
        <button onClick={() => run(() => draft(x.evidence, true))}>
          Draft with model
        </button>
        <p>
          Draft RFI uses a template. The model selects a clarification question
          from checked options. You decide what to submit.
        </p>
      </section>
    );
  }
  const login = (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        const body = Object.fromEntries(new FormData(e.currentTarget));
        const action = (e.nativeEvent as SubmitEvent).submitter?.getAttribute(
          "value",
        );
        run(async () => {
          const x = await call("/api/auth/" + action, body);
          sessionStorage.token = x.token;
          await load("", true);
        });
      }}
    >
      <h2>Project account</h2>
      <p>Sessions last 12 hours. Hosted accounts and data are temporary.</p>
      <label>
        Email
        <input name="email" type="email" required />
      </label>
      <label>
        Password
        <input name="password" type="password" minLength={10} required />
      </label>
      <button value="login">Sign in</button>
      <button value="register">Register</button>
    </form>
  );
  const brand = (
    <h2 className="brand">
      <Building2 /> SiteClause <em>AI</em>
    </h2>
  );
  const note = <div role="status">{busy ? "Working…" : message}</div>;
  if (!data)
    return (
      <main className="welcome">
        {brand}
        <div className="hero">
          <small>Construction contract intelligence</small>
          <h1>From conflicting clauses to a clear question.</h1>
          <p>
            Compare requirements, trace each finding to its source and prepare a
            request for information for human review.
          </p>
          <button className="primary" disabled={busy} onClick={() => run(demo)}>
            Explore Live Demo <ArrowUpRight size={18} />
          </button>
          <p>Fictional project · Private session · No sign-up</p>
        </div>
        {note}
        {login}
      </main>
    );
  async function change(status: string) {
    const body: Item = { version: rfi?.version, status };
    if (rfi?.status !== "Review")
      for (const k of [
        "subject",
        "description",
        "reviewer",
        "question",
        "cost",
        "schedule",
      ])
        body[k] = rfi?.[k];
    const saved = await call(base + "/rfis/" + rfi?.id, body, "PATCH");
    F(saved);
    await load(pid);
    M("Saved · " + status);
  }
  return (
    <div className="shell">
      <aside>
        {brand}
        <small>Workspace</small>
        <h3>{data.project?.name || "Choose project"}</h3>
        <nav>
          {nav.map((n, i) => {
            const Icon = icons[i];
            return (
              <button
                key={n}
                disabled={!pid && ![1, 7, 8, 9].includes(i)}
                aria-current={i === page ? "page" : undefined}
                onClick={() => go(i)}
              >
                <Icon size={18} />
                {n}
              </button>
            );
          })}
        </nav>
        <button
          onClick={() =>
            run(async () => {
              await call("/api/auth/logout", {});
              sessionStorage.clear();
              location.reload();
            })
          }
        >
          Sign out
        </button>
      </aside>
      <main>
        <header>
          <small>
            {data.project?.role} / {data.project?.name}
          </small>
          <span>
            {data.temporary
              ? "Temporary demo · Public data only"
              : "Local workspace"}
          </span>
        </header>
        <h1>{nav[page]}</h1>
        {note}
        <fieldset disabled={busy}>
          {page === 0 && (
            <>
              <div className="grid stats">
                {blocks.map((n, i) => (
                  <button key={n} onClick={() => go([2, 3, 4, 5][i])}>
                    <strong>{counts[i]}</strong>
                    {n}
                  </button>
                ))}
              </div>
              <div className="hero">
                <small>
                  {docs.some((x) => x.doc_type === "Fictional excerpt")
                    ? "Fictional project · Bayview"
                    : "Project review"}
                </small>
                <h2>{data.project.name}</h2>
                <p>
                  {findings.length
                    ? "Compare the cited values and conditions. Ask for clarification before choosing a requirement."
                    : "Open the library to inspect your evidence."}
                </p>
                <button
                  className="primary"
                  onClick={() => go(findings.length ? 4 : 2)}
                >
                  {findings.length ? "Review evidence" : "Open documents"}
                </button>
                <button onClick={() => go(3)}>Search project</button>
              </div>
              <h2>Review activity</h2>
              {data.events.length === 0 && (
                <p>Saved decisions and searches will appear here.</p>
              )}
            </>
          )}
          {page === 1 && (
            <>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const name = new FormData(e.currentTarget).get("name");
                  run(async () =>
                    load((await call("/api/projects", { name })).id, true),
                  );
                }}
              >
                <label>
                  Project name
                  <input name="name" required maxLength={120} />
                </label>
                <button className="primary">Create project</button>
              </form>
              {projects.map((x) => (
                <button key={x.id} onClick={() => run(() => load(x.id, true))}>
                  {x.name}
                </button>
              ))}
            </>
          )}
          {page === 2 && (
            <>
              {data.temporary ? (
                <p>
                  Uploads are available in the local installation. Use fictional
                  excerpts here.
                </p>
              ) : (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const f = new FormData(e.currentTarget),
                      rev = String(f.get("revision"));
                    f.delete("revision");
                    run(async () => {
                      const x = await call(
                        base + "/upload?revision=" + encodeURIComponent(rev),
                        f,
                      );
                      await load(pid);
                      M(x.error || x.status);
                    });
                  }}
                >
                  <label>
                    Authorized files only · PDF, DOCX, CSV, XLSX, TXT up to 25
                    MB
                    <input required name="file" type="file" />
                  </label>
                  <label>
                    Revision
                    <input name="revision" required defaultValue="Rev 1" />
                  </label>
                  <button className="primary">Upload and index</button>
                </form>
              )}
              {searchBox}
              {!docs.length && <p>No indexed documents yet.</p>}
              {docs
                .filter((d) => match(d.file_name))
                .map((d) => (
                  <article key={d.id}>
                    <small>
                      {d.doc_type} · {d.revision} · {d.status}
                    </small>
                    <h3>{d.file_name}</h3>
                    {d.error || (
                      <button
                        onClick={() =>
                          run(async () =>
                            S(await call(base + "/documents/" + d.id)),
                          )
                        }
                      >
                        View passages
                      </button>
                    )}
                    <button
                      onClick={() => {
                        if (
                          confirm(
                            "Remove document and search index? Saved RFI evidence is retained.",
                          )
                        )
                          run(async () => {
                            await call(
                              base + "/documents/" + d.id,
                              undefined,
                              "DELETE",
                            );
                            await load(pid, true);
                          });
                      }}
                    >
                      Remove
                    </button>
                  </article>
                ))}
            </>
          )}
          {page === 3 && (
            <>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const b = Object.fromEntries(new FormData(e.currentTarget));
                  R(undefined);
                  run(async () => {
                    R(await call(base + "/ask", { ...b, live: !!b.live }));
                    await load(pid);
                  });
                }}
              >
                <label>
                  Ask about project requirements
                  <input
                    name="question"
                    required
                    defaultValue="What concrete strength is required for parking columns?"
                  />
                </label>
                <select name="document" aria-label="Document">
                  <option value="">All documents</option>
                  {docs.map((d) => (
                    <option value={d.id} key={d.id}>
                      {d.file_name} · {d.revision}
                    </option>
                  ))}
                </select>
                {!data.temporary && (
                  <>
                    <select name="mode" aria-label="Retrieval mode">
                      {["hybrid_rerank", "vector", "keyword", "hybrid"].map(
                        (m) => (
                          <option key={m}>{m}</option>
                        ),
                      )}
                    </select>
                    <label>
                      <input type="checkbox" name="live" />
                      Use configured model for quote selection
                    </label>
                  </>
                )}
                <button className="primary">Search</button>
              </form>
              {result && (
                <>
                  <small>
                    {result.provider} · {result.trace.mode} ·{" "}
                    {result.trace.total_ms} ms
                  </small>
                  <h2>
                    {result.abstained ? "Unanswered" : "Closest source excerpt"}
                  </h2>
                  <p>{result.answer}</p>
                  {result.evidence.map((v: Item) => excerpt(v))}
                </>
              )}
            </>
          )}
          {page === 4 && (
            <>
              <p>
                First 40 passages · up to 20 candidate pairs. Select any two
                passages in Documents for manual comparison.
              </p>
              {selected.length > 0 && (
                <button
                  disabled={selected.length !== 2}
                  onClick={() =>
                    run(async () =>
                      W(
                        await call(
                          base +
                            "/compare?left=" +
                            selected[0].chunk_id +
                            "&right=" +
                            selected[1].chunk_id,
                        ),
                      ),
                    )
                  }
                >
                  Compare selected ({selected.length}/2)
                </button>
              )}
              {pair && comparison(pair)}
              {!findings.length && (
                <p>
                  No automatic matches. Coverage is limited to supported
                  numerical clauses.
                </p>
              )}
              {findings.map(comparison)}
            </>
          )}
          {page === 5 && (
            <>
              <button onClick={() => run(() => draft())}>
                Create manual RFI
              </button>
              {searchBox}
              <select
                aria-label="Status"
                value={status}
                onChange={(e) => H(e.target.value)}
              >
                <option value="">All statuses</option>
                {[
                  "Draft",
                  "Review",
                  "Approved",
                  "Rejected",
                  "Changes requested",
                ].map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
              {rfis
                .filter(
                  (x) =>
                    match(x.subject + x.id) && (!status || status === x.status),
                )
                .map((x) => (
                  <article key={x.id}>
                    <button onClick={() => F(x)}>
                      {x.id} · {x.subject || "Untitled"} / {x.status}
                    </button>
                  </article>
                ))}
              {!rfis.length && (
                <p>Draft from a comparison or start a manual request.</p>
              )}
              {rfi && (
                <section>
                  <small>
                    {rfi.id} · {rfi.status} · Version {rfi.version}
                  </small>
                  <h2>{data.project.name}</h2>
                  {rfi.generation && (
                    <article>
                      <strong>
                        {
                          {
                            live: "Live model selection",
                            cached: "Cached model selection",
                            template: "Template draft",
                            fallback: "Template fallback",
                            abstained: "Model abstained · template draft",
                          }[String(rfi.generation.mode)]
                        }
                      </strong>
                      <p>
                        {rfi.generation.model} {rfi.generation.reason}{" "}
                        {rfi.generation.output_tokens
                          ? " · " +
                            rfi.generation.output_tokens +
                            " output tokens · " +
                            rfi.generation.total_ms +
                            " ms"
                          : ""}
                      </p>
                      {rfi.finding && (
                        <p>
                          Original question · {rfi.finding.clarification} Check{" "}
                          {rfi.finding.missing_information.join(", ")}.
                          Comparison is deterministic. Review any edits against
                          both sources.
                        </p>
                      )}
                    </article>
                  )}
                  {Object.entries({
                    subject: "Subject",
                    reviewer: "Responsible reviewer",
                    description: "Description",
                    question: "Clarification requested",
                    cost: "Cost impact",
                    schedule: "Schedule impact",
                  }).map(([k, label]) => (
                    <label key={k}>
                      {label}
                      <textarea
                        rows={k === "description" ? 4 : 2}
                        readOnly={
                          !["Draft", "Changes requested"].includes(rfi.status)
                        }
                        value={rfi[k]}
                        onChange={(e) => F({ ...rfi, [k]: e.target.value })}
                      />
                    </label>
                  ))}
                  {rfi.evidence.map((x: Item) => excerpt(x))}
                  {(rfi.status === "Review"
                    ? ["Approved", "Rejected", "Changes requested"]
                    : ["Draft", "Changes requested"].includes(rfi.status)
                      ? ["Draft", "Review"]
                      : []
                  ).map((s, i) => (
                    <button
                      className={i === 0 ? "primary" : ""}
                      key={s}
                      onClick={() => run(() => change(s))}
                    >
                      {
                        (
                          {
                            Draft: "Save draft",
                            Review: "Submit for review",
                            Approved: "Approve",
                            Rejected: "Reject",
                            "Changes requested": "Request changes",
                          } as Item
                        )[s]
                      }
                    </button>
                  ))}
                  <button
                    onClick={() =>
                      run(() => call(base + "/rfis/" + rfi.id + "/export.pdf"))
                    }
                  >
                    Export saved PDF
                  </button>
                  <p>Internal decision only. No external transmission.</p>
                  {rfi.history.map((x: Item) => (
                    <details key={x.time}>
                      <summary>
                        {x.time} · {x.status}
                      </summary>
                      {x.snapshot.subject} / {x.snapshot.description} /{" "}
                      {x.snapshot.question}
                    </details>
                  ))}
                </section>
              )}
            </>
          )}
          {[0, 6].includes(page) &&
            data.events?.slice(0, page === 0 ? 3 : 100).map((x: Item) => (
              <article key={x.id}>
                <small>
                  {new Date(x.created_at).toLocaleString()} ·{" "}
                  {x.actor.slice(0, 8)}
                </small>
                <h3>{x.action}</h3>
                {x.target} · {JSON.parse(x.payload).duration_ms} ms
              </article>
            ))}
          {page === 7 && (
            <>
              <p>
                {catalog.length} public references · Search titles and
                disciplines. Open the publisher’s PDF to inspect requirements.
                Guide alternatives require project selection.
              </p>
              {searchBox}
              {catalog
                .filter((x) => match([x.id, x.title, x.discipline].join(" ")))
                .map((x) => (
                  <article key={x.id}>
                    <small>
                      {x.publisher} · {x.id} · {x.date} · {x.revision}
                    </small>
                    <h3>{x.title}</h3>
                    <p>
                      {x.discipline} · {x.pages} pages
                    </p>
                    <a href={x.url} target="_blank" rel="noreferrer">
                      Open original PDF ↗
                    </a>
                  </article>
                ))}
            </>
          )}
          {page === 8 && (
            <>
              <p>
                Local automated evaluation · 100 source-derived lexical lookups
                over public PDFs, 120 controlled comparison cases, 25 template
                drafts and 30 absent term probes. No human grading.
              </p>
              <div className="grid">
                {Object.entries(metrics).map(([k, v]) => (
                  <article key={k}>
                    <small>{k}</small>
                    <h2>{Number(Number(v).toFixed(3))}</h2>
                  </article>
                ))}
              </div>
            </>
          )}
          {page === 9 && (
            <section>
              <h2>Processing</h2>
              <p>
                {data.temporary
                  ? "Keyword retrieval and deterministic comparison. Temporary storage. Optional SmolLM2 question selection in Compare."
                  : "Local SQLite. Search results identify active retrieval and model fallback."}
              </p>
              <h2>External systems</h2>
              <p>Mock connector · Disconnected. No external RFI delivery.</p>
            </section>
          )}
        </fieldset>
      </main>
      {sources.length > 0 && (
        <dialog open aria-label="Source passages">
          <button onClick={() => S([])}>Close</button>
          {sources.map((x) => (
            <div key={x.chunk_id}>
              {excerpt(x, false)}
              <button
                onClick={() => {
                  T(
                    [
                      ...selected.filter((y) => y.chunk_id !== x.chunk_id),
                      x,
                    ].slice(-2),
                  );
                  S([]);
                  go(4);
                }}
              >
                Select for comparison
              </button>
            </div>
          ))}
        </dialog>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
