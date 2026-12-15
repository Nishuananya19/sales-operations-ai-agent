
import { useEffect, useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";

function formatINR(value) {
  if (value === null || value === undefined || value === "") {
    return "Not recorded";
  }

  return `₹${Number(value).toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  })}`;
}

function formatLakhs(value) {
  if (value === null || value === undefined) return "—";
  return `₹${(Number(value) / 100000).toFixed(2)}L`;
}

function App() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  const [summary, setSummary] = useState(null);
  const [overdue, setOverdue] = useState([]);
  const [performanceReport, setPerformanceReport] = useState(null);
  const [config, setConfig] = useState(null);

  const [dashboardLoading, setDashboardLoading] = useState(true);
  const [dashboardError, setDashboardError] = useState("");

  const [recordId, setRecordId] = useState("D-1011");
  const [proposedDate, setProposedDate] = useState("2026-12-22");
  const [proposal, setProposal] = useState(null);
  const [dateMessage, setDateMessage] = useState("");
  const [dateLoading, setDateLoading] = useState(false);

  const performance = performanceReport?.performance ?? [];

  useEffect(() => {
    loadDashboard();
  }, []);

  async function loadDashboard() {
    setDashboardLoading(true);
    setDashboardError("");

    try {
      const [
        configRes,
        summaryRes,
        overdueRes,
        performanceRes,
      ] = await Promise.all([
        fetch(`${API}/config`),
        fetch(`${API}/sales/summary`),
        fetch(`${API}/sales/overdue`),
        fetch(`${API}/sales/performance/report`),
      ]);

      const responses = [
        configRes,
        summaryRes,
        overdueRes,
        performanceRes,
      ];

      if (responses.some((response) => !response.ok)) {
        throw new Error("Unable to load dashboard data.");
      }

      const [
        configData,
        summaryData,
        overdueData,
        performanceData,
      ] = await Promise.all(
        responses.map((response) => response.json())
      );

      setConfig(configData);
      setSummary(summaryData);
      setOverdue(overdueData);
      setPerformanceReport(performanceData);
    } catch (error) {
      setDashboardError(
        `${error.message} Please check whether the backend is running.`
      );
    } finally {
      setDashboardLoading(false);
    }
  }

  async function sendQuestion(e) {
    e.preventDefault();

    if (!question.trim() || loading) return;

    const currentQuestion = question.trim();

    setQuestion("");
    setLoading(true);

    setMessages((previous) => [
      ...previous,
      { type: "user", text: currentQuestion },
    ]);

    try {
      const response = await fetch(`${API}/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: currentQuestion,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Request failed");
      }

      setMessages((previous) => [
        ...previous,
        {
          type: "assistant",
          data,
        },
      ]);
    } catch (error) {
      setMessages((previous) => [
        ...previous,
        {
          type: "error",
          text: error.message,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  async function createProposal(e) {
    e.preventDefault();

    if (dateLoading) return;

    setDateLoading(true);
    setDateMessage("");
    setProposal(null);

    try {
      const response = await fetch(
        `${API}/sales/date-change/propose`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            record_id: recordId.trim(),
            proposed_date: proposedDate,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Could not create proposal"
        );
      }

      setProposal(data);
      setDateMessage(
        "Proposal created. Waiting for your approval."
      );
    } catch (error) {
      setDateMessage(error.message);
    } finally {
      setDateLoading(false);
    }
  }

  async function decideProposal(action) {
    if (!proposal || dateLoading) return;

    setDateLoading(true);
    setDateMessage("");

    try {
      const response = await fetch(
        `${API}/sales/date-change/${action}/${proposal.record_id}`,
        {
          method: "POST",
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Action failed");
      }

      setDateMessage(data.message || "Request completed.");
      setProposal(null);

      await loadDashboard();
    } catch (error) {
      setDateMessage(error.message);
    } finally {
      setDateLoading(false);
    }
  }

  function renderAssistantEvidence(data) {
    const answer = data.answer || {};

    const customerRecords = answer.customer_records || [];
    const recommendations = answer.recommendations || [];
    const overdueRecords = answer.overdue_records || [];
    const missingDates = answer.missing_follow_up_dates || [];
    const performanceRows = answer.performance || [];
    const omissions = answer.omissions || [];
    const targetConflicts = answer.target_conflicts || [];
    const references = answer.playbook_reference || [];

    return (
      <>
        {/* Customer evidence */}
        {customerRecords.map((record) => (
          <div
            className="evidence-card"
            key={record.record_id}
          >
            <div className="evidence-heading">
              <strong>{record.customer_name}</strong>
              <span>{record.record_id}</span>
            </div>

            <div className="evidence-grid">
              <span>Owner</span>
              <strong>{record.owner_name || "Unassigned"}</strong>

              <span>Stage</span>
              <strong>{record.deal_stage || "Not recorded"}</strong>

              <span>City</span>
              <strong>{record.city || "Not recorded"}</strong>

              <span>Deal value</span>
              <strong>{formatINR(record.deal_value_inr)}</strong>

              <span>Last interaction</span>
              <strong>
                {record.last_interaction_date || "Not recorded"}
              </strong>

              <span>Next follow-up</span>
              <strong>
                {record.next_follow_up_date || "Not recorded"}
              </strong>
            </div>

            {record.notes && (
              <p className="notes">{record.notes}</p>
            )}
          </div>
        ))}

        {/* Sales summary */}
        {answer.total_records !== undefined && (
          <div className="evidence-card">
            <h3>Sales summary</h3>
            <div className="evidence-grid">
              <span>Total opportunities</span>
              <strong>{answer.total_records}</strong>

              <span>Total deal value</span>
              <strong>{formatINR(answer.total_deal_value)}</strong>

              <span>Valid deal values</span>
              <strong>{answer.valid_deal_value_records}</strong>

              <span>Invalid deal values</span>
              <strong>{answer.invalid_deal_value_records}</strong>
            </div>
          </div>
        )}

        {/* Overdue records */}
        {overdueRecords.length > 0 && (
          <div className="evidence-card">
            <h3>Overdue follow-ups</h3>
            {overdueRecords.map((record) => (
              <div
                className="overdue-item"
                key={record.record_id}
              >
                <div>
                  <strong>{record.customer_name}</strong>
                  <small>
                    {record.record_id} ·{" "}
                    {record.owner_name || "Unassigned"}
                  </small>
                </div>
                <span>
                  {record.next_follow_up_date}
                </span>
              </div>
            ))}
          </div>
        )}

        {missingDates.length > 0 && (
          <div className="evidence-card">
            <h3>Missing follow-up dates</h3>
            {missingDates.map((record) => (
              <p key={record.record_id}>
                {record.record_id} — {record.customer_name}
              </p>
            ))}
            <p className="notes">
              Missing dates are unknown, not automatically overdue.
            </p>
          </div>
        )}

        {/* Performance report */}
        {performanceRows.length > 0 && (
          <div className="evidence-card">
            <h3>Sales performance</h3>

            {performanceRows.map((person) => (
              <div
                className="performance-evidence"
                key={person.owner_name}
              >
                <strong>{person.owner_name}</strong>
                <p>
                  Target: {formatINR(person.monthly_target_inr)}
                </p>
                <p>
                  Won: {formatINR(person.won_value_inr)}
                </p>
                <p>
                  Achievement:{" "}
                  {Number(
                    person.achievement_percentage
                  ).toFixed(2)}%
                </p>
                <p>
                  Supporting records:{" "}
                  {person.contributing_record_ids?.length
                    ? person.contributing_record_ids.join(", ")
                    : "No qualifying December wins"}
                </p>
              </div>
            ))}
          </div>
        )}

        {/* Missing data and conflicts */}
        {omissions.length > 0 && (
          <div className="evidence-card">
            <h3>Data omissions</h3>
            {omissions.map((item, index) => (
              <p key={`${item.record_id}-${index}`}>
                <strong>{item.record_id}:</strong> {item.reason}
              </p>
            ))}
          </div>
        )}

        {targetConflicts.length > 0 && (
          <div className="evidence-card">
            <h3>Target conflicts</h3>
            {targetConflicts.map((item) => (
              <p key={item.owner_name}>
                {item.owner_name}: {item.reason}
              </p>
            ))}
          </div>
        )}

        {/* Recommendations */}
        {recommendations.map((recommendation, index) => (
          <div className="recommendation" key={index}>
            ✓ {recommendation}
          </div>
        ))}

        {references.length > 0 && (
          <p className="references">
            Playbook evidence: {references.join(", ")}
          </p>
        )}

        {answer.calculation_note && (
          <p className="references">
            Calculation note: {answer.calculation_note}
          </p>
        )}

        {answer.message && (
          <p>{answer.message}</p>
        )}

        {data.reference_date && (
          <p className="references">
            Reference date: {data.reference_date}
          </p>
        )}
      </>
    );
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">S</div>
          <div>
            <h2>SalesPilot</h2>
            <span>Operations AI</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <div className="nav-item active">▦ Dashboard</div>
        <div className="nav-item">✧ AI Assistant</div>
        <div className="nav-item">◷ Follow-up Manager</div>

        <div className="sidebar-bottom">
          <div className="status-dot" />
          Backend connection
          <span className="online">
            {dashboardError ? "Offline" : dashboardLoading ? "Checking" : "Connected"}
          </span>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <p className="eyebrow">SALES OPERATIONS</p>
            <h1>Dashboard</h1>
          </div>

          <div className="demo-badge">
            {config?.demo_mode === true
              ? "DEMO MODE"
              : config?.mode === "openai"
                ? `LIVE AI · ${config.model || "Configured model"}`
                : "CHECKING MODE"}
          </div>
        </header>

        <section className="welcome">
          <div>
            <p className="eyebrow light">
              YOUR SALES WORKSPACE
            </p>
            <h2>Make smarter sales decisions.</h2>
            <p>
              Explore opportunities, identify overdue follow-ups,
              and get evidence-based recommendations.
            </p>
          </div>
          <div className="welcome-symbol">✧</div>
        </section>

        {dashboardError && (
          <div className="error-box">
            {dashboardError}
            <button onClick={loadDashboard}>
              Retry
            </button>
          </div>
        )}

        <section className="metrics">
          <div className="metric-card">
            <span>Total opportunities</span>
            <strong>
              {dashboardLoading
                ? "..."
                : summary?.total_records ?? "—"}
            </strong>
            <small>Records in sales dataset</small>
          </div>

          <div className="metric-card">
            <span>Total deal value</span>
            <strong>
              {dashboardLoading
                ? "..."
                : formatLakhs(summary?.total_deal_value)}
            </strong>
            <small>Combined opportunity value</small>
          </div>

          <div className="metric-card">
            <span>Overdue follow-ups</span>
            <strong>
              {dashboardLoading ? "..." : overdue.length}
            </strong>
            <small>Open opportunities past due</small>
          </div>

          <div className="metric-card">
            <span>Sales representatives</span>
            <strong>
              {dashboardLoading ? "..." : performance.length}
            </strong>
            <small>With recorded monthly targets</small>
          </div>
        </section>

        {/* Salesperson performance table */}
        <section className="panel performance-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">DECEMBER 2026</p>
              <h2>Salesperson performance</h2>
            </div>
            <span className="demo-label">
              Reference: {performanceReport?.reference_date || "—"}
            </span>
          </div>

          {dashboardLoading ? (
            <p>Loading performance...</p>
          ) : performance.length === 0 ? (
            <p>No performance data available.</p>
          ) : (
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>Salesperson</th>
                    <th>Monthly target</th>
                    <th>Won value</th>
                    <th>Achievement</th>
                    <th>Supporting records</th>
                  </tr>
                </thead>

                <tbody>
                  {performance.map((person) => (
                    <tr key={person.owner_name}>
                      <td>{person.owner_name}</td>
                      <td>{formatINR(person.monthly_target_inr)}</td>
                      <td>{formatINR(person.won_value_inr)}</td>
                      <td>
                        {Number(
                          person.achievement_percentage
                        ).toFixed(2)}%
                      </td>
                      <td>
                        {person.contributing_record_ids?.length
                          ? person.contributing_record_ids.join(", ")
                          : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {performanceReport?.calculation_note && (
            <p className="references">
              {performanceReport.calculation_note}
            </p>
          )}

          {performanceReport?.omissions?.length > 0 && (
            <div className="omissions">
              <h3>Data omissions</h3>
              {performanceReport.omissions.map((item, index) => (
                <p key={`${item.record_id}-${index}`}>
                  <strong>{item.record_id}:</strong> {item.reason}
                </p>
              ))}
            </div>
          )}

          {performanceReport?.target_conflicts?.length > 0 && (
            <div className="omissions">
              <h3>Target conflicts</h3>
              {performanceReport.target_conflicts.map((item) => (
                <p key={item.owner_name}>
                  {item.owner_name}: {item.reason}
                </p>
              ))}
            </div>
          )}
        </section>

        <section className="content-grid">
          <div className="panel assistant-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">AI WORKSPACE</p>
                <h2>Sales Assistant</h2>
              </div>

              <span className="demo-label">
                {config?.demo_mode === true
                  ? "Simulated AI"
                  : config?.mode === "openai"
                    ? "Live AI"
                    : "Checking"}
              </span>
            </div>

            <div className="chat-area">
              {messages.length === 0 && (
                <div className="empty-chat">
                  <div className="chat-icon">✧</div>
                  <h3>Ask your sales assistant</h3>
                  <p>
                    Ask questions about customers, sales performance,
                    or overdue follow-ups.
                  </p>

                  <div className="suggestions">
                    {[
                      "What is the status of Sunvale Produce?",
                      "Show me overdue follow-ups",
                      "Show sales performance",
                      "Show sales summary",
                    ].map((item) => (
                      <button
                        key={item}
                        onClick={() => setQuestion(item)}
                      >
                        {item} →
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {messages.map((message, index) => (
                <div
                  className={`message ${message.type}`}
                  key={index}
                >
                  {message.type === "user" && (
                    <div className="user-bubble">
                      {message.text}
                    </div>
                  )}

                  {message.type === "error" && (
                    <div className="error-box">
                      {message.text}
                    </div>
                  )}

                  {message.type === "assistant" && (
                    <div className="assistant-bubble">
                      <div className="answer-mode">
                        {message.data.simulated
                          ? "SIMULATED RESPONSE"
                          : message.data.mode === "openai"
                            ? "AI RESPONSE"
                            : "APPLICATION RESPONSE"}
                      </div>

                      <p>{message.data.answer_text}</p>

                      {renderAssistantEvidence(message.data)}
                    </div>
                  )}
                </div>
              ))}

              {loading && (
                <div className="loading">
                  Assistant is thinking...
                </div>
              )}
            </div>

            <form
              className="chat-input"
              onSubmit={sendQuestion}
            >
              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask about a customer or sales performance..."
              />

              <button
                disabled={loading || !question.trim()}
              >
                {loading ? "..." : "Send ↑"}
              </button>
            </form>
          </div>

          <div className="right-column">
            <div className="panel date-panel">
              <p className="eyebrow">APPROVAL WORKFLOW</p>
              <h2>Change follow-up date</h2>

              <p className="panel-description">
                Propose a date change. The CSV is updated only
                after approval.
              </p>

              <form onSubmit={createProposal}>
                <label>Record ID</label>
                <input
                  value={recordId}
                  onChange={(e) => setRecordId(e.target.value)}
                  required
                />

                <label>Proposed date</label>
                <input
                  type="date"
                  value={proposedDate}
                  onChange={(e) => setProposedDate(e.target.value)}
                  required
                />

                <button
                  className="primary-button"
                  disabled={dateLoading}
                >
                  {dateLoading ? "Processing..." : "Create proposal"}
                </button>
              </form>

              {proposal && (
                <div className="proposal-card">
                  <span className="pending-tag">
                    AWAITING APPROVAL
                  </span>

                  <h3>{proposal.customer_name}</h3>
                  <p>Record: {proposal.record_id}</p>

                  <div className="date-comparison">
                    <div>
                      <small>Current date</small>
                      <strong>
                        {proposal.current_date ||
                          proposal.old_date ||
                          "Not recorded"}
                      </strong>
                    </div>

                    <div>
                      <small>Proposed date</small>
                      <strong>{proposal.proposed_date}</strong>
                    </div>
                  </div>

                  <button
                    type="button"
                    className="approve-button"
                    disabled={dateLoading}
                    onClick={() => decideProposal("approve")}
                  >
                    Approve change
                  </button>

                  <button
                    type="button"
                    className="reject-button"
                    disabled={dateLoading}
                    onClick={() => decideProposal("reject")}
                  >
                    Reject change
                  </button>
                </div>
              )}

              {dateMessage && (
                <p className="date-message">
                  {dateMessage}
                </p>
              )}
            </div>

            <div className="panel overdue-panel">
              <p className="eyebrow">FOLLOW-UP TRACKER</p>
              <h2>Overdue opportunities</h2>

              {dashboardLoading ? (
                <p className="panel-description">
                  Loading overdue records...
                </p>
              ) : overdue.length === 0 ? (
                <p className="panel-description">
                  No overdue opportunities found.
                </p>
              ) : (
                overdue.slice(0, 5).map((item) => (
                  <div
                    className="overdue-item"
                    key={item.record_id}
                  >
                    <div>
                      <strong>{item.customer_name}</strong>
                      <small>
                        {item.record_id} ·{" "}
                        {item.owner_name || "Unassigned"}
                      </small>
                    </div>

                    <span>{item.next_follow_up_date}</span>
                  </div>
                ))
              )}
            </div>
          </div>
        </section>

        <footer>
          SalesPilot · Evidence-based sales operations · Local demo
        </footer>
      </main>
    </div>
  );
}

export default App;
