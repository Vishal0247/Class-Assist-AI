import React, { useEffect, useState } from 'react';
import { Users, MessageSquare, Star, TrendingUp } from 'lucide-react';
import { fetchTeachers, fetchAllReviews } from '../api';

const Dashboard = () => {
  const [teachers, setTeachers] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([fetchTeachers().catch(() => []), fetchAllReviews().catch(() => [])])
      .then(([t, r]) => { setTeachers(t); setReviews(r); })
      .finally(() => setLoading(false));
  }, []);

  const uniqueTeachers = [...new Set(teachers.map(r => r[2]))].length;
  const uniqueSections = [...new Set(teachers.map(r => r[0]))].length;
  const avgRating = reviews.length > 0
    ? (reviews.reduce((sum, r) => sum + (r[3] || 0), 0) / reviews.length).toFixed(1) : '—';

  const stats = [
    { label: 'Total Teachers', value: loading ? '...' : uniqueTeachers, icon: Users, color: 'text-blue-600 dark:text-blue-400', bg: 'bg-blue-50 dark:bg-blue-900/30' },
    { label: 'Sections', value: loading ? '...' : uniqueSections, icon: TrendingUp, color: 'text-purple-600 dark:text-purple-400', bg: 'bg-purple-50 dark:bg-purple-900/30' },
    { label: 'Reviews', value: loading ? '...' : reviews.length, icon: MessageSquare, color: 'text-rose-600 dark:text-rose-400', bg: 'bg-rose-50 dark:bg-rose-900/30' },
    { label: 'Avg Rating', value: loading ? '...' : avgRating, icon: Star, color: 'text-amber-600 dark:text-amber-400', bg: 'bg-amber-50 dark:bg-amber-900/30' },
  ];

  const recentTeachers = teachers.slice(0, 6).map(r => ({ name: r[2], subject: r[1], section: r[0] }));
  const recentReviews = reviews.slice(0, 4).map(r => ({ teacher: r[2], subject: r[1], rating: r[3], text: r[4] }));

  return (
    <div className="p-6 max-w-6xl mx-auto h-full overflow-y-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Dashboard</h1>
        <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Overview of your AI College Assistant data</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {stats.map((s, i) => {
          const Icon = s.icon;
          return (
            <div key={i} className="bg-white dark:bg-slate-800 p-5 rounded-2xl border border-gray-100 dark:border-slate-700 shadow-sm flex items-center gap-3 transition-colors">
              <div className={`w-11 h-11 rounded-xl ${s.bg} flex items-center justify-center shrink-0`}>
                <Icon size={20} className={s.color} />
              </div>
              <div>
                <p className="text-xs text-gray-500 dark:text-slate-400 font-medium">{s.label}</p>
                <p className="text-2xl font-bold text-gray-900 dark:text-white">{s.value}</p>
              </div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Teachers */}
        <div className="bg-white dark:bg-slate-800 rounded-2xl border border-gray-100 dark:border-slate-700 shadow-sm overflow-hidden transition-colors">
          <div className="p-4 border-b border-gray-100 dark:border-slate-700 flex items-center gap-2">
            <Users size={16} className="text-purple-600 dark:text-purple-400" />
            <h2 className="font-semibold text-gray-800 dark:text-slate-200 text-sm">Teachers in Database</h2>
          </div>
          <div className="divide-y divide-gray-50 dark:divide-slate-700/50">
            {loading ? [...Array(4)].map((_, i) => (
              <div key={i} className="h-12 bg-gray-50 dark:bg-slate-700/30 animate-pulse m-3 rounded-lg" />
            )) : recentTeachers.map((t, i) => (
              <div key={i} className="flex items-center gap-3 px-4 py-3">
                <div className="w-8 h-8 rounded-full bg-purple-100 dark:bg-purple-900/40 flex items-center justify-center text-purple-700 dark:text-purple-300 text-xs font-bold shrink-0">
                  {t.name.charAt(0)}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 dark:text-slate-200 truncate">{t.name}</p>
                  <p className="text-xs text-gray-400 dark:text-slate-500 truncate">{t.subject} · {t.section}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Reviews */}
        <div className="bg-white dark:bg-slate-800 rounded-2xl border border-gray-100 dark:border-slate-700 shadow-sm overflow-hidden transition-colors">
          <div className="p-4 border-b border-gray-100 dark:border-slate-700 flex items-center gap-2">
            <Star size={16} className="text-amber-500" />
            <h2 className="font-semibold text-gray-800 dark:text-slate-200 text-sm">Recent Reviews</h2>
          </div>
          <div className="divide-y divide-gray-50 dark:divide-slate-700/50">
            {loading ? [...Array(4)].map((_, i) => (
              <div key={i} className="h-14 bg-gray-50 dark:bg-slate-700/30 animate-pulse m-3 rounded-lg" />
            )) : recentReviews.length === 0 ? (
              <p className="text-center text-gray-400 dark:text-slate-500 text-sm py-8">No reviews yet.</p>
            ) : recentReviews.map((r, i) => (
              <div key={i} className="px-4 py-3">
                <div className="flex items-center justify-between mb-1">
                  <p className="text-sm font-medium text-gray-900 dark:text-slate-200">{r.teacher}</p>
                  <div className="flex">
                    {[1,2,3,4,5].map(s => <Star key={s} size={11} className={s <= r.rating ? 'fill-amber-400 text-amber-400' : 'text-gray-200 dark:text-slate-600'} />)}
                  </div>
                </div>
                <p className="text-xs text-gray-500 dark:text-slate-400 truncate">{r.text || 'No comment.'}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
