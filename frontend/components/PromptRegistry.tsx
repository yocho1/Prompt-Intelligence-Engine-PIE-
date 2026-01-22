'use client';

import { useState } from 'react';
import { promptsAPI } from '@/lib/api';

interface Version {
  version_id: string;
  status: string;
  description: string;
  created_at: number;
  metrics: {
    executions: number;
    quality: number;
  };
}

export default function PromptRegistry() {
  const [agentName, setAgentName] = useState('executor');
  const [versions, setVersions] = useState<Version[]>([]);
  const [bestVersion, setBestVersion] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const agents = [
    { id: 'planner', label: 'Planner', icon: '📋' },
    { id: 'executor', label: 'Executor', icon: '⚡' },
    { id: 'critic', label: 'Critic', icon: '🎯' },
    { id: 'refiner', label: 'Refiner', icon: '✨' },
    { id: 'safety', label: 'Safety', icon: '🛡️' },
  ];

  const handleLoadVersions = async () => {
    setLoading(true);
    setError('');
    try {
      const result = await promptsAPI.list(agentName);
      setVersions(result.versions || []);
      
      try {
        const best = await promptsAPI.getBest(agentName, 'quality_score', 1);
        setBestVersion(best);
      } catch (err) {
        // No versions yet
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load versions');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full gap-6">
      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <div className="w-8 h-8 bg-gradient-to-br from-purple-400 to-pink-400 rounded-lg flex items-center justify-center text-white font-bold text-sm">
            📚
          </div>
          <label className="heading-sm">Select Agent</label>
        </div>
        <div className="grid grid-cols-3 gap-2 sm:grid-cols-5">
          {agents.map((agent) => (
            <button
              key={agent.id}
              onClick={() => setAgentName(agent.id)}
              className={`py-3 px-3 rounded-lg text-sm font-medium transition text-center ${
                agentName === agent.id
                  ? 'glass border border-purple-500/50 bg-purple-500/20 text-purple-300'
                  : 'glass border border-white/10 text-gray-400 hover:border-white/20'
              }`}
            >
              <span className="text-lg block mb-1">{agent.icon}</span>
              {agent.label}
            </button>
          ))}
        </div>
        <button
          onClick={handleLoadVersions}
          disabled={loading}
          className="mt-4 btn-primary disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
        >
          {loading && <span className="loading-spinner"></span>}
          {loading ? 'Loading...' : '📖 Load Versions'}
        </button>
      </div>

      {error && (
        <div className="card border-red-500/50 bg-red-500/10 animate-slideDown">
          <div className="flex items-center gap-3">
            <span className="text-2xl">❌</span>
            <div>
              <p className="heading-sm text-red-400">Failed to Load</p>
              <p className="text-sm text-red-300 mt-1">{error}</p>
            </div>
          </div>
        </div>
      )}

      {bestVersion && (
        <div className="card animate-slideDown border-purple-500/50 bg-gradient-to-br from-purple-500/10 to-pink-500/10">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 bg-gradient-to-br from-yellow-400 to-amber-400 rounded-lg flex items-center justify-center font-bold text-lg">
              🏆
            </div>
            <h2 className="heading-sm">Best Performing Version</h2>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="glass rounded-lg p-3 border border-white/5">
              <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Version ID</p>
              <p className="text-sm font-mono font-bold text-cyan-300 mt-2 break-all">{bestVersion.version_id}</p>
            </div>
            <div className="glass rounded-lg p-3 border border-white/5">
              <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Quality</p>
              <p className="text-sm font-bold text-green-300 mt-2">{(bestVersion.value || 0).toFixed(2)}</p>
            </div>
            <div className="glass rounded-lg p-3 border border-white/5">
              <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider">Executions</p>
              <p className="text-sm font-bold text-purple-300 mt-2">{bestVersion.metrics?.executions || 0}</p>
            </div>
          </div>
        </div>
      )}

      {versions.length > 0 && (
        <div className="card animate-slideDown">
          <h2 className="heading-sm mb-4">📋 All Versions ({versions.length})</h2>
          <div className="space-y-2 max-h-96 overflow-auto">
            {versions.map((version) => (
              <div key={version.version_id} className="glass rounded-lg p-3 border border-white/5 hover:border-white/10 transition">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <p className="font-semibold text-white break-all text-sm">{version.version_id}</p>
                    <div className="flex items-center gap-2 mt-2">
                      <span className={`text-xs px-2 py-1 rounded font-semibold ${
                        version.status === 'active' 
                          ? 'bg-green-500/20 text-green-300'
                          : 'bg-gray-500/20 text-gray-300'
                      }`}>
                        {version.status.toUpperCase()}
                      </span>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-lg font-bold text-cyan-300">{version.metrics.quality.toFixed(2)}</p>
                    <p className="text-xs text-gray-400 mt-1">{version.metrics.executions} runs</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!loading && versions.length === 0 && !error && (
        <div className="card glass rounded-lg border-2 border-dashed border-white/20 p-8 text-center">
          <p className="text-gray-400 text-lg">📭 No versions found</p>
          <p className="text-gray-500 text-sm mt-2">Load an agent to see its prompt versions</p>
        </div>
      )}
    </div>
  );
}
