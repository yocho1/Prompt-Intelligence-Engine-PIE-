'use client';

import { useState } from 'react';
import { orchestratorAPI } from '@/lib/api';

interface ExecutionLog {
  timestamp: number;
  agent: string;
  action: string;
  success: boolean;
  tokens_used: number;
  latency_ms: number;
}

export default function ChatInterface() {
  const [input, setInput] = useState('');
  const [output, setOutput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [metrics, setMetrics] = useState<Record<string, any>>({});
  const [logs, setLogs] = useState<ExecutionLog[]>([]);
  const [showLogs, setShowLogs] = useState(false);

  const handleExecute = async () => {
    if (!input.trim()) return;

    setLoading(true);
    setError('');
    setOutput('');
    setMetrics({});
    setLogs([]);

    try {
      const result = await orchestratorAPI.execute(input, {
        audience: 'general',
        format: 'detailed',
      });

      if (result.success) {
        setOutput(typeof result.output === 'string' ? result.output : JSON.stringify(result.output, null, 2));
        setMetrics(result.metrics || {});
        setLogs(result.execution_logs || []);
      } else {
        setError(result.error || 'Execution failed');
        setOutput('');
      }
    } catch (err: any) {
      setError(err.message || 'Failed to execute request');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleExecute();
    }
  };

  return (
    <div className="flex flex-col h-full gap-6">
      {/* Input Section */}
      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <div className="w-8 h-8 gradient-cyan rounded-lg flex items-center justify-center text-white font-bold text-sm">
            ✨
          </div>
          <label className="heading-sm">Your Prompt</label>
        </div>
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Enter your prompt here... (Shift+Enter for new line, Enter to execute)"
          className="w-full px-4 py-3 rounded-xl bg-white/5 border border-white/10 text-white placeholder-gray-500 focus:outline-none focus:border-cyan-500/50 focus:bg-white/10 resize-none transition"
          rows={4}
          disabled={loading}
        />
        <button
          onClick={handleExecute}
          disabled={loading || !input.trim()}
          className="mt-4 btn-primary disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
        >
          {loading && <span className="loading-spinner"></span>}
          {loading ? 'Executing...' : '🎯 Execute Pipeline'}
        </button>
      </div>

      {/* Error Section */}
      {error && (
        <div className="card border-red-500/50 bg-red-500/10 animate-slideDown">
          <div className="flex items-center gap-3">
            <span className="text-2xl">❌</span>
            <div>
              <p className="heading-sm text-red-400">Execution Failed</p>
              <p className="text-sm text-red-300 mt-1">{error}</p>
            </div>
          </div>
        </div>
      )}

      {/* Output Section */}
      {output && (
        <div className="card animate-slideDown">
          <div className="flex items-center gap-2 mb-4">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-green-400 to-cyan-400 flex items-center justify-center text-white font-bold">
              ✓
            </div>
            <h2 className="heading-sm">Output</h2>
          </div>
          <div className="bg-black/30 p-4 rounded-xl border border-white/5 overflow-auto max-h-64 font-mono text-sm">
            <pre className="text-cyan-200 whitespace-pre-wrap break-words">{output}</pre>
          </div>
        </div>
      )}

      {/* Metrics Section */}
      {Object.keys(metrics).length > 0 && (
        <div className="card animate-slideDown">
          <div className="flex items-center gap-2 mb-4">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-purple-400 to-pink-400 flex items-center justify-center text-white font-bold">
              📊
            </div>
            <h2 className="heading-sm">Performance Metrics</h2>
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {Object.entries(metrics).map(([key, value]) => (
              <div key={key} className="glass rounded-xl p-4 border border-white/10 hover:border-cyan-500/30 transition">
                <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider">{key.replace(/_/g, ' ')}</p>
                <p className="text-2xl font-bold gradient-text mt-2">
                  {typeof value === 'number' ? value.toFixed(2) : JSON.stringify(value)}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Execution Timeline */}
      {logs.length > 0 && (
        <div className="card animate-slideDown">
          <button
            onClick={() => setShowLogs(!showLogs)}
            className="flex items-center gap-3 heading-sm hover:text-cyan-400 transition w-full group"
          >
            <span className="text-lg">⚙️</span>
            <span>Execution Timeline</span>
            <span className="text-xs bg-cyan-500/20 text-cyan-300 px-2 py-1 rounded font-mono">{logs.length} steps</span>
            <span className="ml-auto transition-transform group-hover:translate-x-1">{showLogs ? '▼' : '▶'}</span>
          </button>
          {showLogs && (
            <div className="mt-4 space-y-2 max-h-96 overflow-auto">
              {logs.map((log, idx) => (
                <div key={idx} className="glass rounded-lg p-3 border border-white/5 hover:border-white/10 transition">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-cyan-400 bg-cyan-500/20 px-2 py-1 rounded">
                          STEP {idx + 1}
                        </span>
                        <span className="font-semibold text-white">{log.agent}</span>
                        <span className={`text-xs font-medium ${log.success ? 'text-green-400' : 'text-red-400'}`}>
                          {log.success ? '✓' : '✗'} {log.action}
                        </span>
                      </div>
                      <div className="flex items-center gap-4 mt-2 text-xs text-gray-400">
                        <span>⏱️ {log.latency_ms.toFixed(0)}ms</span>
                        <span>🎫 {log.tokens_used} tokens</span>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
