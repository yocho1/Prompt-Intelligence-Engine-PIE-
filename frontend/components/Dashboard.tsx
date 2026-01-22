'use client';

import { useState } from 'react';
import ChatInterface from '@/components/ChatInterface';
import InjectionDetector from '@/components/InjectionDetector';
import PromptRegistry from '@/components/PromptRegistry';

type Tab = 'chat' | 'security' | 'registry';

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<Tab>('chat');

  const tabs = [
    { id: 'chat' as Tab, label: 'Chat', icon: '⚡', desc: 'Orchestrated Execution' },
    { id: 'security' as Tab, label: 'Security', icon: '🛡️', desc: 'Threat Detection' },
    { id: 'registry' as Tab, label: 'Registry', icon: '📚', desc: 'Prompt Versions' },
  ];

  return (
    <div className="relative flex flex-col h-screen overflow-hidden">
      {/* Animated background gradient */}
      <div className="absolute inset-0 -z-10">
        <div className="absolute top-0 left-1/4 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl animate-pulse"></div>
        <div className="absolute top-1/3 right-1/4 w-80 h-80 bg-purple-500/10 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '1s' }}></div>
      </div>

      {/* Header */}
      <div className="border-b border-white/10 glass-dark backdrop-blur-md px-8 py-6">
        <div className="max-w-7xl mx-auto">
          <div className="flex items-center gap-3 mb-8">
            <div className="w-10 h-10 gradient-cyan rounded-xl flex items-center justify-center font-bold text-white">
              ⚙️
            </div>
            <div>
              <h1 className="heading-lg gradient-text">Prompt Intelligence Engine</h1>
              <p className="text-sm text-gray-400 mt-1">Senior-Level Prompt Engineering & Multi-Agent Orchestration</p>
            </div>
          </div>

          {/* Tab Navigation */}
          <div className="flex gap-2">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`relative px-6 py-3 rounded-xl font-medium transition-all duration-300 group ${
                  activeTab === tab.id
                    ? 'bg-gradient-to-r from-cyan-500/20 to-blue-500/20 border border-cyan-500/50 text-cyan-200'
                    : 'text-gray-400 hover:text-gray-200 border border-transparent hover:border-white/10'
                }`}
              >
                <span className="flex items-center gap-2">
                  <span className="text-lg">{tab.icon}</span>
                  <span>{tab.label}</span>
                </span>
                {activeTab === tab.id && (
                  <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-gradient-to-r from-cyan-400 to-blue-400 rounded-full"></div>
                )}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto px-8 py-8">
        <div className="max-w-7xl mx-auto h-full">
          {activeTab === 'chat' && <ChatInterface />}
          {activeTab === 'security' && <InjectionDetector />}
          {activeTab === 'registry' && <PromptRegistry />}
        </div>
      </div>
    </div>
  );
}
