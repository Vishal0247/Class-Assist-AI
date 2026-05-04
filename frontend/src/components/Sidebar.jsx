import React from 'react';
import { LayoutDashboard, MessageSquare, Star, ShieldCheck, Sun, Moon } from 'lucide-react';

const Sidebar = ({ activeTab, setActiveTab, isDark, toggleDark }) => {
  const tabs = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'chat', label: 'AI Chat', icon: MessageSquare },
    { id: 'teachers', label: 'Teacher Ratings', icon: Star },
    { id: 'admin', label: 'Admin Panel', icon: ShieldCheck },
  ];

  return (
    <div className="w-60 bg-white dark:bg-slate-800 border-r border-gray-200 dark:border-slate-700 flex flex-col h-full transition-colors duration-200">
      {/* Logo */}
      <div className="p-5 pb-4">
        <h1 className="text-lg font-bold text-gray-900 dark:text-white flex items-center gap-2">
          <span className="bg-purple-600 text-white p-1.5 rounded-lg text-sm">AI</span>
          College Assistant
        </h1>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 space-y-0.5 mt-2">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-purple-50 dark:bg-purple-900/40 text-purple-700 dark:text-purple-300'
                  : 'text-gray-600 dark:text-slate-400 hover:bg-gray-50 dark:hover:bg-slate-700/50 hover:text-gray-900 dark:hover:text-slate-200'
              }`}
            >
              <Icon size={17} className={isActive ? 'text-purple-600 dark:text-purple-400' : 'text-gray-400 dark:text-slate-500'} />
              {tab.label}
            </button>
          );
        })}
      </nav>

      {/* Bottom: Dark mode toggle */}
      <div className="p-4 border-t border-gray-100 dark:border-slate-700">
        <button
          onClick={toggleDark}
          className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-gray-600 dark:text-slate-400 hover:bg-gray-50 dark:hover:bg-slate-700/50 hover:text-gray-900 dark:hover:text-slate-200 transition-colors"
        >
          {isDark
            ? <Sun size={17} className="text-amber-400" />
            : <Moon size={17} className="text-gray-400" />
          }
          {isDark ? 'Light Mode' : 'Dark Mode'}
        </button>
      </div>
    </div>
  );
};

export default Sidebar;
