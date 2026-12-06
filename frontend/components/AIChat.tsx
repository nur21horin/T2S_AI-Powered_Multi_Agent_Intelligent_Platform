"use client";

import Link from "next/link";
import { type FormEvent, useEffect, useRef, useState } from "react";

import {
  AIAgentResult,
  ApiError,
  ConversationTurn,
  getAIConversation,
  hasAccessToken,
  sendAIChat,
} from "@/lib/api";

type ChatEntry = {
  id: string;
  role: "user" | "assistant";
  content: string;
  selectedAgents?: string[];
  agentResults?: AIAgentResult[];
  error?: boolean;
  authenticationRequired?: boolean;
};

function formatAgentResult(result: unknown): string {
  if (typeof result === "string") return result;
  if (result === null || result === undefined) return "No result details returned.";
  return JSON.stringify(result, null, 2) ?? String(result);
}

export default function AIChat() {
  const [messages, setMessages] = useState<ChatEntry[]>([]);
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(false);
  const [authenticated, setAuthenticated] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setAuthenticated(hasAccessToken());
    const initialPrompt = window.sessionStorage.getItem("t2s_ai_initial_prompt");
    if (initialPrompt) {
      setDraft(initialPrompt);
      window.sessionStorage.removeItem("t2s_ai_initial_prompt");
    }
    const savedConversationId = window.sessionStorage.getItem("t2s_ai_conversation_id");
    setConversationId(savedConversationId);
    if (savedConversationId && hasAccessToken()) {
      void getAIConversation(savedConversationId)
        .then((history) => {
          setMessages(history.messages.map((message) => ({
            id: crypto.randomUUID(),
            role: message.role,
            content: message.content,
          })));
        })
        .catch((error: unknown) => {
          if (error instanceof ApiError && error.status === 404) {
            window.sessionStorage.removeItem("t2s_ai_conversation_id");
            setConversationId(null);
          }
        });
    }
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, loading]);

  async function submitMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const message = draft.trim();
    if (!message || loading) return;

    const previousMessages = messages;
    setDraft("");
    setLoading(true);
    setMessages((current) => [
      ...current,
      { id: crypto.randomUUID(), role: "user", content: message },
    ]);

    const context: ConversationTurn[] = previousMessages
      .filter((entry) => !entry.error)
      .slice(-12)
      .map(({ role, content }) => ({ role, content }));

    try {
      const result = await sendAIChat(message, context, conversationId);
      if (result.conversation_id) {
        setConversationId(result.conversation_id);
        window.sessionStorage.setItem("t2s_ai_conversation_id", result.conversation_id);
      }
      setAuthenticated(true);
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: result.answer,
          selectedAgents: result.selected_agents,
          agentResults: result.agent_results,
          error: !result.success,
        },
      ]);
    } catch (error) {
      const authError = error instanceof ApiError && error.status === 401;
      setAuthenticated(!authError && hasAccessToken());
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content:
            error instanceof Error
              ? error.message
              : "The request could not be completed. Please try again.",
          error: true,
          authenticationRequired: authError,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function clearConversation() {
    if (!loading) {
      setMessages([]);
      setConversationId(null);
      window.sessionStorage.removeItem("t2s_ai_conversation_id");
    }
  }

  return (
    <div className="space-y-8">
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-violet-300">T2S MULTI-AGENT AI</p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight md:text-4xl">
            AI Assistant
          </h1>
          <p className="mt-3 max-w-2xl text-sm leading-6 text-gray-400 md:text-base">
            Ask for study help, learning resources, assignment details, skills guidance, careers, research, teams, or platform support.
          </p>
        </div>
        {messages.length > 0 && (
          <button
            type="button"
            onClick={clearConversation}
            disabled={loading}
            className="rounded-xl border border-white/10 px-4 py-2 text-sm text-gray-300 transition hover:border-violet-400/40 hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
          >
            New conversation
          </button>
        )}
      </section>

      {!authenticated && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300/20 bg-amber-300/5 p-4 text-sm">
          <p className="text-amber-100/90">
            Sign in to chat. Your AI requests use your authenticated T2S account.
          </p>
          <Link href="/login" className="font-semibold text-violet-300 hover:text-violet-200">
            Sign in
          </Link>
        </div>
      )}

      <section
        aria-label="AI conversation"
        aria-live="polite"
        className="min-h-[420px] rounded-2xl border border-white/10 bg-white/[0.035] p-4 sm:p-6"
      >
        {messages.length === 0 ? (
          <div className="flex min-h-[360px] flex-col items-center justify-center text-center">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-violet-400/10 text-2xl text-violet-300">
              ✳
            </div>
            <h2 className="mt-5 text-lg font-semibold">What would you like help with?</h2>
            <p className="mt-2 max-w-md text-sm leading-6 text-gray-400">
              The assistant can bring together relevant T2S specialists and show which agents contributed.
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-2">
              {["Help me plan my career", "Suggest research opportunities", "Find an actual research team", "How can I build a balanced team?"].map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  onClick={() => setDraft(suggestion)}
                  className="rounded-full border border-white/10 px-3 py-2 text-xs text-gray-300 transition hover:border-violet-400/40 hover:text-white"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-5">
            {messages.map((entry) => (
              <article
                key={entry.id}
                className={`max-w-3xl rounded-2xl border p-4 sm:p-5 ${
                  entry.role === "user"
                    ? "ml-auto border-violet-400/20 bg-violet-500/10"
                    : entry.error
                      ? "border-rose-400/20 bg-rose-400/5"
                      : "border-white/10 bg-[#0c1120]"
                }`}
              >
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-gray-500">
                  {entry.role === "user" ? "You" : "T2S AI"}
                </p>
                <p className="whitespace-pre-wrap text-sm leading-7 text-gray-100">{entry.content}</p>

                {entry.authenticationRequired && (
                  <Link href="/login" className="mt-3 inline-block text-sm font-semibold text-violet-300 hover:text-violet-200">
                    Sign in again
                  </Link>
                )}

                {entry.selectedAgents && entry.selectedAgents.length > 0 && (
                  <div className="mt-4 border-t border-white/10 pt-4">
                    <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-gray-500">
                      Agents involved
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {entry.selectedAgents.map((agent) => (
                        <span key={agent} className="rounded-full bg-violet-400/10 px-3 py-1 text-xs text-violet-200">
                          {agent}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {entry.agentResults && entry.agentResults.length > 0 && (
                  <div className="mt-3 space-y-2">
                    {entry.agentResults.map((agentResult) => (
                      <details key={agentResult.agent} className="rounded-xl border border-white/10 bg-black/10 px-3 py-2">
                        <summary className="cursor-pointer text-xs text-gray-300">
                          {agentResult.agent} · {agentResult.success ? "completed" : "could not complete"}
                        </summary>
                        <pre className="mt-3 max-h-72 overflow-auto whitespace-pre-wrap break-words text-xs leading-5 text-gray-400">
                          {agentResult.success
                            ? formatAgentResult(agentResult.result)
                            : agentResult.error ?? "This agent could not complete its part."}
                        </pre>
                      </details>
                    ))}
                  </div>
                )}
              </article>
            ))}
            {loading && (
              <div role="status" className="max-w-3xl rounded-2xl border border-white/10 bg-[#0c1120] p-4 text-sm text-violet-200">
                <span className="mr-2 inline-block animate-pulse">●</span>
                T2S is thinking…
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </section>

      <form onSubmit={submitMessage} className="rounded-2xl border border-white/10 bg-[#0c1120] p-3 sm:p-4">
        <label htmlFor="ai-chat-message" className="sr-only">Message T2S AI</label>
        <textarea
          id="ai-chat-message"
          rows={3}
          maxLength={4000}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Ask a question or describe what you want to work on..."
          className="w-full resize-y bg-transparent px-2 py-2 text-sm leading-6 text-white outline-none placeholder:text-gray-500"
        />
        <div className="flex items-center justify-between gap-3 border-t border-white/10 pt-3">
          <p className="text-xs text-gray-500">Your conversation context is sent with each message.</p>
          <button
            type="submit"
            disabled={loading || !draft.trim()}
            className="rounded-xl bg-violet-500 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-violet-400 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "Sending…" : "Send message"}
          </button>
        </div>
      </form>
    </div>
  );
}
