import { useState, useRef, useEffect } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

function App() {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);

  const chatEndRef = useRef(null);
  const [isNarrow, setIsNarrow] = useState(window.innerWidth < 960);

  // track window width for responsive layout
  useEffect(() => {
    const onResize = () => setIsNarrow(window.innerWidth < 960);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  // auto-scroll to bottom when messages change
  useEffect(() => {
    if (chatEndRef.current) {
      chatEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, loading]);

  // -------- helper: normalize citations/sources from backend ----------
  const extractCitations = (data) => {
    if (Array.isArray(data.citations)) return data.citations;
    if (Array.isArray(data.sources)) return data.sources;
    return [];
  };

  // -------- ask question ----------
  const askQuestion = async (e) => {
    e?.preventDefault();
    if (!question.trim() || loading) return;

    const userMsg = { role: "user", content: question };
    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });

      const data = await res.json();

      const assistantMsg = {
        role: "assistant",
        content: data.answer ?? "No answer returned from backend.",
        citations: extractCitations(data),
      };

      setMessages((prev) => [...prev, assistantMsg]);
      setQuestion("");
    } catch (err) {
      console.error(err);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            "⚠️ Error calling backend. Check the server logs for more details.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  // -------- upload PDFs ----------
  const uploadFiles = async () => {
    if (!files.length || uploading) return;

    setUploading(true);

    const form = new FormData();
    files.forEach((f) => form.append("files", f));

    try {
      const res = await fetch(`${API_BASE}/upload`, {
        method: "POST",
        body: form,
      });

      const data = await res.json();

      const filesProcessed = data.files_processed || data.documents || [];
      const addedChunks =
        typeof data.added_chunks === "number" ? data.added_chunks : "some";

      const msgText =
        (data.message || "Upload successful") +
        ` (${filesProcessed.length} file(s), ${addedChunks} chunks indexed)`;

      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: msgText },
      ]);

      setFiles([]);
    } catch (err) {
      console.error(err);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "⚠️ Upload failed." },
      ]);
    } finally {
      setUploading(false);
    }
  };

  // -------- styles ----------
  const rootStyle = {
    minHeight: "100vh",
    margin: 0,
    padding: 16,
    boxSizing: "border-box",
    background:
      "radial-gradient(circle at top left, #1e293b 0, #020617 55%, #000 100%)",
    display: "flex",
    justifyContent: "center",
    alignItems: "stretch",
    fontFamily:
      'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
    color: "#e5e7eb",
  };

  const shellStyle = {
    width: "100%",
    maxWidth: 1100,
    height: "100%",
    maxHeight: "100vh", // keep entire app within viewport
    background: "rgba(15,23,42,0.97)",
    borderRadius: 18,
    border: "1px solid rgba(148,163,184,0.35)",
    padding: 20,
    display: "flex",
    flexDirection: "column",
    gap: 16,
    boxShadow: "0 24px 60px rgba(15,23,42,0.85)",
    boxSizing: "border-box",
  };

  const headerStyle = {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: 12,
    paddingBottom: 8,
    borderBottom: "1px solid rgba(148,163,184,0.4)",
  };

  const layoutStyle = {
    display: "grid",
    gridTemplateColumns: isNarrow
      ? "minmax(0, 1fr)"
      : "minmax(0, 2.3fr) minmax(260px, 1.1fr)",
    gap: 16,
    marginTop: 4,
    flex: 1, // consume vertical space
    minHeight: 0,
  };

  const chatWindowStyle = {
    background: "rgba(15,23,42,0.95)",
    borderRadius: 14,
    border: "1px solid rgba(51,65,85,0.95)",
    padding: 12,
    flex: 1,
    minHeight: 0,
    overflowY: "auto",
    boxSizing: "border-box",
  };

  const chatRowStyle = (role) => ({
    display: "flex",
    justifyContent: role === "user" ? "flex-end" : "flex-start",
    marginBottom: 10,
    gap: 8,
  });

  const avatarStyle = (role) => ({
    width: 26,
    height: 26,
    borderRadius: "999px",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    fontSize: 11,
    flexShrink: 0,
    background:
      role === "user"
        ? "linear-gradient(135deg,#0ea5e9,#22d3ee)"
        : "linear-gradient(135deg,#4f46e5,#22c55e)",
    color: role === "user" ? "#0b1120" : "#e5e7eb",
  });

  const bubbleStyle = (role) => ({
    maxWidth: "75%",
    padding: "8px 10px",
    borderRadius: 12,
    borderBottomLeftRadius: role === "assistant" ? 4 : 12,
    borderBottomRightRadius: role === "user" ? 4 : 12,
    fontSize: 13,
    lineHeight: 1.4,
    boxShadow: "0 10px 28px rgba(15,23,42,0.75)",
    background:
      role === "user"
        ? "linear-gradient(135deg,#0ea5e9,#1d4ed8)"
        : "linear-gradient(135deg,#111827,#020617)",
    border:
      role === "assistant"
        ? "1px solid rgba(55,65,81,0.95)"
        : "1px solid transparent",
    color: role === "user" ? "#e0f2fe" : "#e5e7eb",
    whiteSpace: "pre-wrap",
  });

  const cardStyle = {
    background: "rgba(15,23,42,0.97)",
    borderRadius: 14,
    border: "1px solid rgba(51,65,85,0.95)",
    padding: 14,
    fontSize: 13,
  };

  const primaryButtonStyle = {
    borderRadius: 999,
    border: "none",
    padding: "8px 16px",
    fontSize: 13,
    fontWeight: 500,
    cursor: "pointer",
    background: "linear-gradient(135deg,#22c55e,#16a34a)",
    color: "#0f172a",
    boxShadow: "0 12px 30px rgba(22,163,74,0.6)",
  };

  const secondaryButtonStyle = {
    borderRadius: 999,
    border: "1px solid rgba(148,163,184,0.9)",
    padding: "8px 16px",
    fontSize: 13,
    fontWeight: 500,
    cursor: "pointer",
    background: "rgba(15,23,42,0.95)",
    color: "#e5e7eb",
  };

  // -------- render ----------
  return (
    <div style={rootStyle}>
      <div style={shellStyle}>
        {/* header */}
        <header style={headerStyle}>
          <div>
            <h2 style={{ margin: 0 }}>RAG Chat Assistant</h2>
            <p
              style={{
                margin: "4px 0 0",
                fontSize: 13,
                color: "#cbd5f5",
              }}
            >
              Ask financial and risk questions about uploaded annual reports,
              with citations to the original pages.
            </p>
          </div>
          <div
            style={{
              fontSize: 11,
              padding: "4px 10px",
              borderRadius: 999,
              border: "1px solid rgba(96,165,250,0.6)",
              background:
                "radial-gradient(circle at top left,#1d4ed8,#0f172a)",
              color: "#e5f0ff",
              whiteSpace: "nowrap",
            }}
          >
            Local prototype · {window.location.hostname}
          </div>
        </header>

        {/* main layout */}
        <div style={layoutStyle}>
          {/* chat column */}
          <section
            style={{
              display: "flex",
              flexDirection: "column",
              gap: 10,
              minHeight: 0,
            }}
          >
            <div style={chatWindowStyle}>
              {messages.length === 0 && (
                <div style={{ fontSize: 13, color: "#cbd5f5" }}>
                  <h4 style={{ margin: "0 0 4px" }}>
                    Start by uploading a report or asking a question
                  </h4>
                  <p style={{ margin: "0 0 4px" }}>Example questions:</p>
                  <ul style={{ margin: 0, paddingLeft: 18 }}>
                    <li>
                      What was the total revenue for Crayon in 2023 according to
                      the annual report?
                    </li>
                    <li>
                      Which was more profitable in 2022 – Crayon or
                      SoftwareOne?
                    </li>
                    <li>What are the most significant risk factors for Uber?</li>
                  </ul>
                </div>
              )}

              {messages.map((m, i) => (
                <div key={i} style={chatRowStyle(m.role)}>
                  <div style={avatarStyle(m.role)}>
                    {m.role === "user" ? "You" : "AI"}
                  </div>
                  <div style={bubbleStyle(m.role)}>
                    <div>{m.content}</div>

                    {/* citations */}
                    {Array.isArray(m.citations) &&
                      m.citations.length > 0 && (
                        <div
                          style={{
                            marginTop: 6,
                            borderTop:
                              "1px dashed rgba(148,163,184,0.7)",
                            paddingTop: 4,
                            fontSize: 11,
                          }}
                        >
                          <div
                            style={{
                              textTransform: "uppercase",
                              letterSpacing: "0.06em",
                              color: "#9ca3af",
                              marginBottom: 3,
                            }}
                          >
                            Citations
                          </div>
                          <div
                            style={{
                              display: "flex",
                              flexWrap: "wrap",
                              gap: 5,
                            }}
                          >
                            {m.citations.map((c, j) => {
                              const doc =
                                c.document ||
                                c.doc_name ||
                                c.metadata?.document ||
                                "Unknown";
                              const page =
                                c.page ??
                                c.metadata?.page ??
                                "N/A";

                              return (
                                <span
                                  key={j}
                                  style={{
                                    fontSize: 11,
                                    borderRadius: 999,
                                    border:
                                      "1px solid rgba(96,165,250,0.7)",
                                    padding: "2px 8px",
                                    background:
                                      "rgba(15,23,42,0.9)",
                                    color: "#dbeafe",
                                  }}
                                >
                                  {doc}, p.{page}
                                </span>
                              );
                            })}
                          </div>
                        </div>
                      )}
                  </div>
                </div>
              ))}

              {loading && (
                <div style={chatRowStyle("assistant")}>
                  <div style={avatarStyle("assistant")}>AI</div>
                  <div style={bubbleStyle("assistant")}>
                    <span>Thinking…</span>
                  </div>
                </div>
              )}

              <div ref={chatEndRef} />
            </div>

            {/* input row */}
            <form
              onSubmit={askQuestion}
              style={{ display: "flex", gap: 8, marginTop: 4 }}
            >
              <textarea
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask something about the uploaded reports…"
                rows={2}
                style={{
                  flex: 1,
                  resize: "none",
                  borderRadius: 10,
                  border: "1px solid rgba(71,85,105,0.95)",
                  padding: "8px 10px",
                  fontSize: 13,
                  background: "rgba(15,23,42,0.97)",
                  color: "#f9fafb",
                }}
              />
              <button
                type="submit"
                disabled={loading || !question.trim()}
                style={{
                  ...primaryButtonStyle,
                  opacity: loading || !question.trim() ? 0.6 : 1,
                  cursor:
                    loading || !question.trim()
                      ? "default"
                      : "pointer",
                }}
              >
                {loading ? "Thinking…" : "Ask"}
              </button>
            </form>
          </section>

          {/* side column */}
          <aside
            style={{
              display: "flex",
              flexDirection: "column",
              gap: 10,
              minHeight: 0,
              overflowY: isNarrow ? "visible" : "auto",
            }}
          >
            <div style={cardStyle}>
              <h4 style={{ margin: "0 0 6px" }}>1. Upload annual reports</h4>
              <p
                style={{
                  margin: "0 0 8px",
                  fontSize: 12,
                  color: "#9ca3af",
                }}
              >
                Select one or more PDFs. The backend will chunk and index them
                into a Chroma vector store.
              </p>

              <div
                style={{
                  borderRadius: 12,
                  border: "1px dashed rgba(148,163,184,0.9)",
                  padding: 10,
                  marginBottom: 8,
                  background: "rgba(15,23,42,0.9)",
                }}
              >
                <input
                  type="file"
                  multiple
                  accept="application/pdf"
                  onChange={(e) =>
                    setFiles(Array.from(e.target.files || []))
                  }
                  style={{ marginBottom: 6 }}
                />
                <div style={{ fontSize: 12, color: "#e5e7eb" }}>
                  {files.length
                    ? `${files.length} file(s) selected`
                    : "No files selected yet."}
                </div>
              </div>

              <button
                onClick={uploadFiles}
                disabled={uploading || !files.length}
                style={{
                  ...secondaryButtonStyle,
                  opacity: uploading || !files.length ? 0.5 : 1,
                  cursor:
                    uploading || !files.length
                      ? "default"
                      : "pointer",
                }}
              >
                {uploading ? "Uploading…" : "Upload & Index"}
              </button>
            </div>

            <div style={cardStyle}>
              <h4 style={{ margin: "0 0 6px" }}>2. Ask smart questions</h4>
              <ul
                style={{
                  margin: 0,
                  paddingLeft: 18,
                  fontSize: 12,
                  color: "#cbd5f5",
                }}
              >
                <li>Include company name and year when possible.</li>
                <li>
                  Try comparisons: “Which company was most profitable in 2022:
                  Crayon, SoftwareOne, or Uber?”
                </li>
                <li>
                  Use follow-ups like “What about the previous year?” – your
                  backend already tracks conversation history.
                </li>
              </ul>
            </div>
          </aside>
        </div>
      </div>
    </div>
  );
}

export default App;
