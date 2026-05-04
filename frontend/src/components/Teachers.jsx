import React, { useEffect, useState } from 'react';
import { Star, Search, X, ChevronRight } from 'lucide-react';
import { fetchTeachers, fetchTeacherReviews, addReview } from '../api';

const StarRating = ({ value, onChange }) => (
  <div className="flex gap-1">
    {[1, 2, 3, 4, 5].map(star => (
      <button key={star} type="button" onClick={() => onChange(star)} className="transition-transform hover:scale-110">
        <Star size={22} className={star <= value ? 'fill-amber-400 text-amber-400' : 'text-gray-300 dark:text-slate-600'} />
      </button>
    ))}
  </div>
);

const ReviewModal = ({ teacher, onClose }) => {
  const [reviews, setReviews] = useState([]);
  const [rating, setRating] = useState(0);
  const [reviewText, setReviewText] = useState('');
  const [section, setSection] = useState('');
  const [subject, setSubject] = useState(teacher.subject || '');
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchTeacherReviews(teacher.name, 10).then(setReviews).catch(() => setReviews([])).finally(() => setLoading(false));
  }, [teacher.name]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!rating || !section || !subject) return;
    setSubmitting(true);
    try {
      await addReview(section, subject, teacher.name, rating, reviewText);
      setSuccess(true);
      setRating(0); setReviewText(''); setSection('');
      const updated = await fetchTeacherReviews(teacher.name, 10);
      setReviews(updated);
    } catch { alert('Failed to submit review.'); }
    finally { setSubmitting(false); }
  };

  const inputCls = "w-full border border-gray-200 dark:border-slate-600 bg-white dark:bg-slate-700 text-gray-900 dark:text-slate-100 placeholder-gray-400 dark:placeholder-slate-400 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-purple-400 transition-colors";

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white dark:bg-slate-800 rounded-2xl shadow-xl w-full max-w-lg max-h-[90vh] overflow-y-auto border border-gray-100 dark:border-slate-700">
        <div className="p-5 border-b border-gray-100 dark:border-slate-700 flex justify-between items-center sticky top-0 bg-white dark:bg-slate-800 rounded-t-2xl">
          <div>
            <h3 className="font-bold text-gray-900 dark:text-white">{teacher.name}</h3>
            <p className="text-sm text-gray-500 dark:text-slate-400">{teacher.subject}</p>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-slate-700 text-gray-500 dark:text-slate-400"><X size={18} /></button>
        </div>

        <div className="p-5 border-b border-gray-100 dark:border-slate-700">
          <h4 className="font-semibold text-gray-800 dark:text-slate-200 mb-3">Write a Review</h4>
          {success && <p className="text-green-600 text-sm mb-2 bg-green-50 dark:bg-green-900/30 p-2 rounded-lg">✅ Review submitted!</p>}
          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <input required value={section} onChange={e => setSection(e.target.value)} placeholder="Your Section (e.g. 324KP)" className={inputCls} />
              <input required value={subject} onChange={e => setSubject(e.target.value)} placeholder="Subject" className={inputCls} />
            </div>
            <div>
              <p className="text-sm text-gray-600 dark:text-slate-400 mb-1.5">Rating</p>
              <StarRating value={rating} onChange={setRating} />
            </div>
            <textarea value={reviewText} onChange={e => setReviewText(e.target.value)} placeholder="Share your thoughts (optional)..."
              rows={2} className={`${inputCls} resize-none`} />
            <button type="submit" disabled={submitting || !rating}
              className="w-full bg-purple-600 hover:bg-purple-700 text-white py-2 rounded-lg text-sm font-medium disabled:opacity-50 transition-colors">
              {submitting ? 'Submitting...' : 'Submit Review'}
            </button>
          </form>
        </div>

        <div className="p-5">
          <h4 className="font-semibold text-gray-800 dark:text-slate-200 mb-3">Student Reviews ({reviews.length})</h4>
          {loading ? (
            <div className="space-y-2">{[1,2,3].map(i => <div key={i} className="h-12 bg-gray-100 dark:bg-slate-700 rounded-lg animate-pulse" />)}</div>
          ) : reviews.length === 0 ? (
            <p className="text-gray-400 dark:text-slate-500 text-sm text-center py-4">No reviews yet. Be the first!</p>
          ) : (
            <div className="space-y-3">
              {reviews.map((rev, i) => (
                <div key={i} className="bg-gray-50 dark:bg-slate-700/50 rounded-xl p-3">
                  <div className="flex justify-between items-center mb-1">
                    <div className="flex">{[1,2,3,4,5].map(s => <Star key={s} size={13} className={s <= rev[3] ? 'fill-amber-400 text-amber-400' : 'text-gray-300 dark:text-slate-600'} />)}</div>
                    <span className="text-xs text-gray-400 dark:text-slate-500">{rev[0]}</span>
                  </div>
                  {rev[4] && <p className="text-sm text-gray-600 dark:text-slate-300">{rev[4]}</p>}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

const Teachers = () => {
  const [teachers, setTeachers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [selectedTeacher, setSelectedTeacher] = useState(null);

  useEffect(() => {
    fetchTeachers().then(data => {
      const seen = new Set();
      const unique = [];
      data.forEach(row => {
        const name = row[2];
        if (!seen.has(name)) { seen.add(name); unique.push({ name, subject: row[1], section: row[0], course: row[3] }); }
      });
      setTeachers(unique);
    }).catch(() => setTeachers([])).finally(() => setLoading(false));
  }, []);

  const filtered = teachers.filter(t =>
    t.name.toLowerCase().includes(search.toLowerCase()) ||
    t.subject.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="p-6 max-w-5xl mx-auto h-full overflow-y-auto">
      {selectedTeacher && <ReviewModal teacher={selectedTeacher} onClose={() => setSelectedTeacher(null)} />}

      <div className="flex justify-between items-end mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Teacher Ratings</h1>
          <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">View and submit feedback for your professors</p>
        </div>
      </div>

      <div className="relative mb-5">
        <Search size={16} className="absolute left-3 top-2.5 text-gray-400 dark:text-slate-500" />
        <input type="text" value={search} onChange={e => setSearch(e.target.value)}
          placeholder="Search by teacher or subject..."
          className="w-full bg-white dark:bg-slate-800 border border-gray-200 dark:border-slate-700 text-gray-900 dark:text-slate-100 placeholder-gray-400 dark:placeholder-slate-500 rounded-xl pl-9 pr-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-purple-500/20 focus:border-purple-500 transition-colors" />
      </div>

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1,2,3,4,5,6].map(i => <div key={i} className="h-36 bg-gray-100 dark:bg-slate-800 rounded-2xl animate-pulse" />)}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filtered.map((t, i) => (
            <button key={i} onClick={() => setSelectedTeacher(t)}
              className="bg-white dark:bg-slate-800 p-5 rounded-2xl border border-gray-100 dark:border-slate-700 shadow-sm hover:shadow-md hover:border-purple-200 dark:hover:border-purple-700 transition-all text-left group">
              <div className="flex justify-between items-start mb-3">
                <div className="w-11 h-11 rounded-full bg-purple-100 dark:bg-purple-900/40 flex items-center justify-center text-purple-700 dark:text-purple-300 font-bold text-lg">
                  {t.name.charAt(0)}
                </div>
                <div className="flex items-center gap-0.5">
                  {[1,2,3,4,5].map(s => <Star key={s} size={13} className="fill-amber-400 text-amber-400" />)}
                </div>
              </div>
              <h3 className="font-bold text-gray-900 dark:text-white mb-0.5 truncate">{t.name}</h3>
              <p className="text-xs text-gray-500 dark:text-slate-400 mb-1 truncate">{t.subject}</p>
              <p className="text-xs text-gray-400 dark:text-slate-500">Section: {t.section}</p>
              <div className="mt-3 pt-3 border-t border-gray-50 dark:border-slate-700/50 flex justify-between items-center">
                <span className="text-xs text-gray-400 dark:text-slate-500">{t.course}</span>
                <span className="text-xs text-purple-600 dark:text-purple-400 font-medium flex items-center gap-0.5 group-hover:gap-1.5 transition-all">
                  Rate <ChevronRight size={12} />
                </span>
              </div>
            </button>
          ))}
          {filtered.length === 0 && (
            <div className="col-span-3 text-center text-gray-400 dark:text-slate-500 py-12">No teachers found.</div>
          )}
        </div>
      )}
    </div>
  );
};

export default Teachers;
