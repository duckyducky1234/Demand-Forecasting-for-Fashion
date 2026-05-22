"use client";

import { FormEvent, Suspense, useState } from "react";

import { ChartCard } from "../../components/ChartCard";
import { ErrorState } from "../../components/ErrorState";
import { LoadingState } from "../../components/LoadingState";
import { useApiClient, useLanguage } from "../../lib/api-hooks";
import { t } from "../../lib/i18n";

type Message = {
  role: "user" | "assistant";
  text: string;
  sources?: string[];
  warnings?: string[];
};

const missingKeyMessage = "Gemini API key is not configured";
const geminiGenerationError = "Gemini could not generate a response";
const emptyAnswerMessage =
  "The assistant could not generate an answer. Please check backend logs and GEMINI_API_KEY configuration.";

function ChatbotPageContent() {
  const language = useLanguage();
  const api = useApiClient();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!input.trim()) {
      return;
    }
    const userMessage = input.trim();
    setMessages((current) => [...current, { role: "user", text: userMessage }]);
    setInput("");
    setLoading(true);
    setError(null);
    try {
      const response = await api.postChat(userMessage);
      const answer = response.answer?.trim() || emptyAnswerMessage;
      if (response.answer.includes(missingKeyMessage)) {
        setError(t(language, "chat.apiKeyMissing"));
      } else if (!response.answer?.trim() || response.answer.includes(geminiGenerationError)) {
        setError(emptyAnswerMessage);
      }
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          text: answer,
          sources: response.sources,
          warnings: response.warnings
        }
      ]);
    } catch (submissionError) {
      const message = submissionError instanceof Error ? submissionError.message : "";
      setError(message && message !== "Failed to fetch" ? message : t(language, "chat.backendOffline"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="space-y-8">
      <section className="space-y-3">
        <p className="text-xs uppercase tracking-[0.3em] text-brand-ocean">{t(language, "pages.chatbot.badge")}</p>
        <h1 className="text-4xl font-semibold tracking-tight text-slate-950">{t(language, "pages.chatbot.title")}</h1>
        <p className="max-w-3xl text-sm leading-7 text-slate-600">{t(language, "pages.chatbot.subtitle")}</p>
      </section>

      <ChartCard title={t(language, "chat.title")} description={t(language, "chat.description")}>
        <div className="space-y-4">
          <div className="space-y-3 rounded-3xl border border-slate-200 bg-white p-4">
            {messages.length === 0 ? (
              <div className="rounded-2xl bg-brand-cream px-4 py-3 text-sm text-slate-600">{t(language, "chat.empty")}</div>
            ) : (
              messages.map((message, index) => (
                <div
                  key={`${message.role}-${index}`}
                  className={`max-w-3xl rounded-2xl px-4 py-3 text-sm leading-7 ${
                    message.role === "user"
                      ? "ml-auto bg-brand-ocean text-white"
                      : "mr-auto bg-brand-cream text-slate-800"
                  }`}
                >
                  <p className="whitespace-pre-wrap">{message.text}</p>
                  {message.role === "assistant" && message.sources?.length ? (
                    <div className="mt-3 border-t border-slate-200 pt-3">
                      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
                        {t(language, "chat.sources")}
                      </p>
                      <ul className="mt-2 space-y-1 text-xs leading-5 text-slate-600">
                        {message.sources.map((source) => (
                          <li key={source}>{source}</li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                  {message.role === "assistant" && message.warnings?.length ? (
                    <div className="mt-3 border-t border-slate-200 pt-3">
                      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
                        {t(language, "chat.warnings")}
                      </p>
                      <ul className="mt-2 space-y-1 text-xs leading-5 text-slate-600">
                        {message.warnings.map((warning) => (
                          <li key={warning}>{warning}</li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                </div>
              ))
            )}
            {loading ? <LoadingState label={t(language, "states.loading")} compact /> : null}
            {error ? <ErrorState message={error} compact /> : null}
          </div>
          <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row">
            <textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              className="min-h-[120px] flex-1 rounded-3xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 shadow-sm outline-none transition focus:border-brand-ocean focus:ring-4 focus:ring-brand-ocean/10"
              placeholder={t(language, "chat.inputPlaceholder")}
            />
            <button
              type="submit"
              disabled={loading}
              className="rounded-3xl bg-brand-ocean px-6 py-3 text-sm font-semibold text-white transition hover:bg-brand-ocean-dark disabled:cursor-not-allowed disabled:opacity-60"
            >
              {t(language, "chat.send")}
            </button>
          </form>
        </div>
      </ChartCard>
    </main>
  );
}

export default function ChatbotPage() {
  return (
    <Suspense fallback={<LoadingState label="Loading dashboard..." />}>
      <ChatbotPageContent />
    </Suspense>
  );
}
