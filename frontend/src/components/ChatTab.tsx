"use client";

import { useState, useEffect, useRef, FormEvent } from "react";
import {
  Brain,
  Trash2,
  Paperclip,
  Link,
  ArrowDownToLine,
  ArrowUpFromLine,
  DollarSign,
  Zap,
  Bot,
} from "lucide-react";
import { GlassCard } from "./GlassCard";
import { MarkdownRenderer } from "./MarkdownRenderer";
import { useChat, useSampleQuestions, useUpload } from "@/hooks/useApi";

export function ChatTab() {
  const { messages, loading, error, sendMessage, clearChat } = useChat();
  const { questions, fetchQuestions } = useSampleQuestions();
  const { upload, loading: uploading, result: uploadResult } = useUpload();
  const [input, setInput] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    fetchQuestions();
  }, [fetchQuestions]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    const q = input.trim();
    setInput("");
    await sendMessage(q);
  };

  const handleQuestionClick = async (question: string) => {
    if (loading) return;
    setInput("");
    await sendMessage(question);
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      await upload(file);
    }
  };

  return (
    <div className="flex gap-6 h-[calc(100vh-180px)]">
      {/* Chat area */}
      <div className="flex-1 flex flex-col">
        <GlassCard className="flex-1 flex flex-col !p-0 overflow-hidden">
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.length === 0 && (
              <div className="flex flex-col items-center justify-center h-full text-center">
                <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-500/20 to-purple-600/20 border border-white/10 flex items-center justify-center mb-4">
                  <Brain className="w-8 h-8 text-blue-400" />
                </div>
                <h3 className="text-lg font-semibold text-white mb-2">
                  AI Sales Analyst
                </h3>
                <p className="text-sm text-slate-400 max-w-md">
                  Ask me anything about your sales data. I can analyze trends,
                  detect anomalies, generate reports, and provide insights.
                </p>
              </div>
            )}

            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex ${
                  msg.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[75%] ${
                    msg.role === "user" ? "chat-user" : "chat-assistant"
                  }`}
                >
                  {/* Message content */}
                  {msg.role === "assistant" ? (
                    <MarkdownRenderer content={msg.content} className="text-sm" />
                  ) : (
                    <div className="text-sm whitespace-pre-wrap">
                      {msg.content}
                    </div>
                  )}

                  {/* Metadata bar */}
                  {msg.role === "assistant" && msg.metadata && (
                    <div className="mt-2 pt-2 border-t border-white/5 flex flex-wrap gap-3 text-[10px] text-slate-500">
                      {msg.metadata.provider && (
                        <span className="flex items-center gap-1"><Link className="w-3 h-3" /> {msg.metadata.provider}</span>
                      )}
                      {msg.metadata.input_tokens && (
                        <span className="flex items-center gap-1">
                          <ArrowDownToLine className="w-3 h-3" /> {msg.metadata.input_tokens} / <ArrowUpFromLine className="w-3 h-3" /> {msg.metadata.output_tokens} tokens
                        </span>
                      )}
                      {msg.metadata.estimated_cost_usd !== undefined && (
                        <span className="flex items-center gap-1"><DollarSign className="w-3 h-3" /> ${msg.metadata.estimated_cost_usd.toFixed(4)}</span>
                      )}
                      {msg.cached && (
                        <span className="text-green-400 flex items-center gap-1"><Zap className="w-3 h-3" /> Cached</span>
                      )}
                      {msg.agents_used && msg.agents_used.length > 0 && (
                        <span className="flex items-center gap-1"><Bot className="w-3 h-3" /> {msg.agents_used.join(" → ")}</span>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div className="flex justify-start">
                <div className="chat-assistant flex items-center gap-2">
                  <div className="spinner" />
                  <span className="text-sm text-slate-400">
                    Analyzing...
                  </span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Input area */}
          <div className="border-t border-white/5 p-4">
            <form onSubmit={handleSubmit} className="flex gap-3">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about your sales data..."
                className="glass-input flex-1"
                disabled={loading}
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="btn-primary"
              >
                {loading ? "..." : "Send"}
              </button>
            </form>
          </div>
        </GlassCard>
      </div>

      {/* Sidebar */}
      <div className="w-72 flex flex-col gap-4">
        {/* Actions */}
        <GlassCard padding="sm">
          <div className="flex flex-col gap-2">
            <button onClick={clearChat} className="btn-secondary text-xs w-full flex items-center justify-center gap-1.5">
              <Trash2 className="w-3 h-3" /> Clear Chat
            </button>
            <button
              onClick={() => fileInputRef.current?.click()}
              className="btn-secondary text-xs w-full flex items-center justify-center gap-1.5"
              disabled={uploading}
            >
              {uploading ? "Uploading..." : <><Paperclip className="w-3 h-3" /> Upload CSV</>}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv"
              onChange={handleFileUpload}
              className="hidden"
            />
            {uploadResult && (
              <p className="text-[10px] text-green-400 text-center">
                ✓ {uploadResult.rows} rows loaded
              </p>
            )}
          </div>
        </GlassCard>

        {/* Sample Questions */}
        <GlassCard padding="sm" className="flex-1 overflow-y-auto">
          <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">
            Sample Questions
          </h4>
          <div className="space-y-2">
            {questions.map((q, i) => (
              <button
                key={i}
                onClick={() => handleQuestionClick(q)}
                disabled={loading}
                className="w-full text-left text-xs text-slate-300 hover:text-white
                           p-2.5 rounded-lg hover:bg-white/5 transition-all duration-150
                           border border-transparent hover:border-white/10"
              >
                {q}
              </button>
            ))}
          </div>
        </GlassCard>
      </div>
    </div>
  );
}
