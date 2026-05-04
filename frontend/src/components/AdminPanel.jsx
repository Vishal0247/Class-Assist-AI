import React, { useState, useEffect } from 'react';
import { Plus, Trash2, Edit3, RefreshCw, UploadCloud, Save, Users, BookOpen, Calendar, AlertCircle, CheckCircle } from 'lucide-react';
import { fetchTeachers, addTeacher, removeTeacher, updateTeacher, bulkAddTeachers, saveTimetable, saveSyllabus, extractRawTextFromImage } from '../api';

const ADMIN_USER = 'admin';
const ADMIN_PASS = 'admin123';

const toBase64 = (file) => new Promise((res, rej) => {
  const reader = new FileReader();
  reader.readAsDataURL(file);
  reader.onload = () => res(reader.result.split(',')[1]);
  reader.onerror = rej;
});

const inputCls = "w-full border border-gray-200 dark:border-slate-600 bg-white dark:bg-slate-700 text-gray-900 dark:text-slate-100 placeholder-gray-400 dark:placeholder-slate-400 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:border-purple-400 transition-colors";

const Alert = ({ type, msg }) => {
  if (!msg) return null;
  const cls = type === 'success'
    ? 'bg-green-50 dark:bg-green-900/30 text-green-700 dark:text-green-400 border-green-200 dark:border-green-800'
    : 'bg-red-50 dark:bg-red-900/30 text-red-700 dark:text-red-400 border-red-200 dark:border-red-800';
  return (
    <div className={`flex items-start gap-2 p-3 rounded-lg text-sm border mb-4 ${cls}`}>
      {type === 'success' ? <CheckCircle size={16} className="mt-0.5 shrink-0" /> : <AlertCircle size={16} className="mt-0.5 shrink-0" />}
      {msg}
    </div>
  );
};

const Login = ({ onLogin }) => {
  const [user, setUser] = useState('');
  const [pass, setPass] = useState('');
  const [err, setErr] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (user === ADMIN_USER && pass === ADMIN_PASS) onLogin();
    else setErr('Invalid username or password.');
  };

  return (
    <div className="h-full flex items-center justify-center bg-gray-50 dark:bg-slate-900">
      <div className="bg-white dark:bg-slate-800 p-8 rounded-2xl border border-gray-100 dark:border-slate-700 shadow-sm w-full max-w-sm">
        <div className="text-center mb-6">
          <div className="w-14 h-14 bg-purple-600 rounded-2xl flex items-center justify-center mx-auto mb-3">
            <span className="text-white text-2xl">🔐</span>
          </div>
          <h2 className="text-xl font-bold text-gray-900 dark:text-white">Admin Panel</h2>
          <p className="text-sm text-gray-500 dark:text-slate-400 mt-1">Sign in to manage your data</p>
        </div>
        <form onSubmit={handleSubmit} className="space-y-3">
          {err && <Alert type="error" msg={err} />}
          <input value={user} onChange={e => setUser(e.target.value)} placeholder="Username" className={inputCls} />
          <input type="password" value={pass} onChange={e => setPass(e.target.value)} placeholder="Password" className={inputCls} />
          <button type="submit" className="w-full bg-purple-600 hover:bg-purple-700 text-white py-2.5 rounded-lg text-sm font-medium transition-colors">
            Sign In
          </button>
        </form>
      </div>
    </div>
  );
};

const TeacherManager = () => {
  const [teachers, setTeachers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [alert, setAlert] = useState(null);
  const [tab, setTab] = useState('view');
  const [editRow, setEditRow] = useState(null);
  const [form, setForm] = useState({ section: '', subject: '', course_code: '', teacher: '', cabin: '' });
  const [bulkSection, setBulkSection] = useState('');
  const [bulkText, setBulkText] = useState('');

  const notify = (type, msg) => { setAlert({ type, msg }); setTimeout(() => setAlert(null), 4000); };
  const load = async () => { setLoading(true); const data = await fetchTeachers().catch(() => []); setTeachers(data); setLoading(false); };
  useEffect(() => { load(); }, []);

  const handleAdd = async (e) => {
    e.preventDefault();
    if (!form.section || !form.subject || !form.teacher) { notify('error', 'Section, Subject, and Teacher are required.'); return; }
    try {
      await addTeacher(form);
      notify('success', `✅ Teacher "${form.teacher}" added!`);
      setForm({ section: '', subject: '', course_code: '', teacher: '', cabin: '' });
      load();
    } catch (err) { notify('error', err?.response?.data?.detail || 'Failed to add.'); }
  };

  const handleBulk = async () => {
    if (!bulkSection || !bulkText) { notify('error', 'Please provide section and data.'); return; }
    const payload = bulkText.split('\n').filter(l => l.trim()).map(line => {
      const p = line.split('|').map(x => x.trim());
      return { section: bulkSection, teacher: p[0] || '', subject: p[1] || '', course_code: p[2] || '' };
    }).filter(p => p.teacher && p.subject);
    if (!payload.length) { notify('error', 'Format: Teacher | Subject | Code'); return; }
    try {
      await bulkAddTeachers(payload);
      notify('success', `✅ Added ${payload.length} entries!`);
      setBulkText(''); load();
    } catch (err) { notify('error', err?.response?.data?.detail || 'Bulk add failed.'); }
  };

  const handleRemove = async (row) => {
    if (!window.confirm(`Remove "${row[2]}"?`)) return;
    try { await removeTeacher(row[0], row[1], row[2]); notify('success', '✅ Removed.'); load(); }
    catch (err) { notify('error', err?.response?.data?.detail || 'Remove failed.'); }
  };

  const handleUpdate = async (e) => {
    e.preventDefault();
    try {
      await updateTeacher({ old_section: editRow[0], old_subject: editRow[1], old_teacher: editRow[2], new_section: form.section, new_subject: form.subject, new_course_code: form.course_code, new_teacher: form.teacher, cabin: form.cabin });
      notify('success', '✅ Updated!');
      setEditRow(null); setForm({ section: '', subject: '', course_code: '', teacher: '', cabin: '' }); load();
    } catch (err) { notify('error', err?.response?.data?.detail || 'Update failed.'); }
  };

  const startEdit = (row) => {
    setEditRow(row);
    setForm({ section: row[0], subject: row[1], course_code: row[3] || '', teacher: row[2], cabin: row[4] || '' });
    setTab('add');
  };

  const tabBtnCls = (id) => `pb-2 px-1 text-sm font-medium border-b-2 -mb-px transition-colors ${tab === id ? 'border-purple-600 text-purple-600 dark:text-purple-400 dark:border-purple-400' : 'border-transparent text-gray-500 dark:text-slate-400 hover:text-gray-700 dark:hover:text-slate-200'}`;

  return (
    <div>
      {alert && <Alert type={alert.type} msg={alert.msg} />}
      <div className="flex gap-2 mb-5 border-b border-gray-100 dark:border-slate-700">
        {[['view', 'View All'], ['add', editRow ? 'Edit Entry' : 'Add Entry'], ['bulk', 'Bulk Add']].map(([id, label]) => (
          <button key={id} onClick={() => { setTab(id); if (id !== 'add') { setEditRow(null); setForm({ section: '', subject: '', course_code: '', teacher: '', cabin: '' }); } }} className={tabBtnCls(id)}>{label}</button>
        ))}
        <button onClick={load} className="ml-auto text-gray-400 dark:text-slate-500 hover:text-gray-600 dark:hover:text-slate-300 pb-2"><RefreshCw size={15} /></button>
      </div>

      {tab === 'add' && (
        <form onSubmit={editRow ? handleUpdate : handleAdd} className="space-y-3 max-w-lg">
          {editRow && <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg p-3 text-sm text-amber-700 dark:text-amber-400">Editing: <strong>{editRow[2]}</strong> — {editRow[1]} ({editRow[0]})</div>}
          <div className="grid grid-cols-2 gap-3">
            {[['section', 'Section', 'e.g. 324KP'], ['subject', 'Subject', 'e.g. CSE310'], ['course_code', 'Course Code', 'e.g. INT330'], ['teacher', 'Teacher Name', 'e.g. Dr. Smith'], ['cabin', 'Cabin', '(optional)']].map(([key, label, ph]) => (
              <div key={key}>
                <label className="text-xs text-gray-600 dark:text-slate-400 font-medium block mb-1">{label}</label>
                <input value={form[key]} onChange={e => setForm(f => ({ ...f, [key]: e.target.value }))} placeholder={ph} className={inputCls} />
              </div>
            ))}
          </div>
          <div className="flex gap-2">
            <button type="submit" className="bg-purple-600 hover:bg-purple-700 text-white px-5 py-2 rounded-lg text-sm font-medium flex items-center gap-1.5">
              {editRow ? <><Edit3 size={14} /> Update</> : <><Plus size={14} /> Add Teacher</>}
            </button>
            {editRow && <button type="button" onClick={() => { setEditRow(null); setForm({ section: '', subject: '', course_code: '', teacher: '', cabin: '' }); }} className="px-4 py-2 border border-gray-200 dark:border-slate-600 rounded-lg text-sm text-gray-600 dark:text-slate-400 hover:bg-gray-50 dark:hover:bg-slate-700">Cancel</button>}
          </div>
        </form>
      )}

      {tab === 'bulk' && (
        <div className="max-w-lg space-y-3">
          <div>
            <label className="text-xs font-medium text-gray-600 dark:text-slate-400 block mb-1">Common Section</label>
            <input value={bulkSection} onChange={e => setBulkSection(e.target.value)} placeholder="e.g. 324KP" className={inputCls} />
          </div>
          <div>
            <label className="text-xs font-medium text-gray-600 dark:text-slate-400 block mb-1">Teacher Data (one per line: Teacher | Subject | Code)</label>
            <textarea value={bulkText} onChange={e => setBulkText(e.target.value)} rows={6}
              placeholder={"Dr. Smith | Data Structures | CSE310\nProf. Lee | Algorithms | CSE311"}
              className={`${inputCls} font-mono resize-none`} />
          </div>
          <button onClick={handleBulk} className="bg-purple-600 hover:bg-purple-700 text-white px-5 py-2 rounded-lg text-sm font-medium flex items-center gap-1.5"><Plus size={14} /> Bulk Add</button>
        </div>
      )}

      {tab === 'view' && (
        <div className="overflow-x-auto rounded-xl border border-gray-100 dark:border-slate-700">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 dark:bg-slate-700/50 text-gray-500 dark:text-slate-400 text-xs uppercase tracking-wider">
                {['Section','Subject','Teacher','Code','Cabin','Actions'].map(h => <th key={h} className="px-4 py-3 text-left font-medium">{h}</th>)}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50 dark:divide-slate-700/50">
              {loading ? [...Array(5)].map((_, i) => (
                <tr key={i}><td colSpan={6} className="px-4 py-3"><div className="h-4 bg-gray-100 dark:bg-slate-700 rounded animate-pulse" /></td></tr>
              )) : teachers.map((row, i) => (
                <tr key={i} className="hover:bg-gray-50 dark:hover:bg-slate-700/30 transition-colors">
                  <td className="px-4 py-3 font-medium text-gray-900 dark:text-slate-200">{row[0]}</td>
                  <td className="px-4 py-3 text-gray-600 dark:text-slate-400 max-w-[150px] truncate">{row[1]}</td>
                  <td className="px-4 py-3 text-gray-900 dark:text-slate-200">{row[2]}</td>
                  <td className="px-4 py-3 text-gray-500 dark:text-slate-500">{row[3]}</td>
                  <td className="px-4 py-3 text-gray-500 dark:text-slate-500">{row[4]}</td>
                  <td className="px-4 py-3">
                    <div className="flex gap-1">
                      <button onClick={() => startEdit(row)} className="p-1.5 rounded-lg hover:bg-blue-50 dark:hover:bg-blue-900/30 text-blue-500 transition-colors"><Edit3 size={14} /></button>
                      <button onClick={() => handleRemove(row)} className="p-1.5 rounded-lg hover:bg-red-50 dark:hover:bg-red-900/30 text-red-500 transition-colors"><Trash2 size={14} /></button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!loading && teachers.length === 0 && <p className="text-center text-gray-400 dark:text-slate-500 text-sm py-8">No entries found.</p>}
        </div>
      )}
    </div>
  );
};

const DocumentUpload = () => {
  const [docType, setDocType] = useState('timetable');
  const [identifier, setIdentifier] = useState('');
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState(null);
  const [uploading, setUploading] = useState(false);

  const handleSave = async () => {
    if (!identifier.trim() || !file) { setStatus({ type: 'error', msg: 'Please provide identifier and file.' }); return; }
    setUploading(true);
    setStatus({ type: 'info', msg: 'Processing...' });
    try {
      let text = '';
      const lowerName = file.name.toLowerCase();
      if (lowerName.endsWith('.txt')) {
        text = await file.text().catch(() => '');
        if (!text.trim()) { setStatus({ type: 'error', msg: 'Could not read text file.' }); setUploading(false); return; }
      } else {
        let mimeType = 'image/jpeg';
        if (lowerName.endsWith('.png')) mimeType = 'image/png';
        else if (lowerName.endsWith('.pdf')) mimeType = 'application/pdf';
        
        setStatus({ type: 'info', msg: 'Running AI Extraction...' });
        const b64 = await toBase64(file);
        text = await extractRawTextFromImage(b64, mimeType);
      }
      if (!text.trim()) { setStatus({ type: 'error', msg: 'No text extracted.' }); setUploading(false); return; }
      if (docType === 'timetable') await saveTimetable(identifier.trim(), text);
      else await saveSyllabus(identifier.trim(), text);
      setStatus({ type: 'success', msg: `✅ ${docType === 'timetable' ? 'Timetable' : 'Syllabus'} saved for "${identifier}"!` });
      setFile(null); setIdentifier('');
    } catch (err) {
      setStatus({ type: 'error', msg: err?.response?.data?.detail || err.message });
    } finally { setUploading(false); }
  };

  return (
    <div className="max-w-lg space-y-4">
      <div className="flex gap-2">
        {[['timetable', 'Timetable', Calendar], ['syllabus', 'Syllabus', BookOpen]].map(([id, label, Icon]) => (
          <button key={id} onClick={() => setDocType(id)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium border transition-colors ${docType === id ? 'bg-purple-600 text-white border-purple-600' : 'bg-white dark:bg-slate-700 text-gray-600 dark:text-slate-300 border-gray-200 dark:border-slate-600 hover:border-purple-300'}`}>
            <Icon size={15} /> {label}
          </button>
        ))}
      </div>

      <div>
        <label className="text-xs font-medium text-gray-600 dark:text-slate-400 block mb-1">{docType === 'timetable' ? 'Section Code' : 'Subject Name'}</label>
        <input value={identifier} onChange={e => setIdentifier(e.target.value)} placeholder={docType === 'timetable' ? 'e.g. 324KP' : 'e.g. CSE310'} className={inputCls} />
      </div>

      <label className="flex flex-col items-center justify-center border-2 border-dashed border-gray-200 dark:border-slate-600 rounded-xl p-8 cursor-pointer hover:border-purple-300 dark:hover:border-purple-600 hover:bg-purple-50/30 dark:hover:bg-purple-900/10 transition-all">
        <input type="file" accept=".png,.jpg,.jpeg,.txt,.pdf" onChange={e => setFile(e.target.files[0])} className="hidden" />
        <UploadCloud size={28} className="text-purple-400 mb-2" />
        {file ? <p className="text-sm font-medium text-gray-800 dark:text-slate-200">{file.name}</p> : (
          <><p className="text-sm font-medium text-gray-700 dark:text-slate-300">Click to upload file</p><p className="text-xs text-gray-400 dark:text-slate-500 mt-1">PNG, JPG, PDF, TXT</p></>
        )}
      </label>

      {status && <Alert type={status.type === 'info' ? 'success' : status.type} msg={status.msg} />}
      <button onClick={handleSave} disabled={uploading}
        className="flex items-center gap-2 bg-purple-600 hover:bg-purple-700 text-white px-5 py-2.5 rounded-lg text-sm font-medium disabled:opacity-50 transition-colors">
        <Save size={15} />
        {uploading ? 'Saving...' : `Save ${docType === 'timetable' ? 'Timetable' : 'Syllabus'}`}
      </button>
    </div>
  );
};

const AdminPanel = () => {
  const [loggedIn, setLoggedIn] = useState(false);
  const [activeSection, setActiveSection] = useState('teachers');

  if (!loggedIn) return <Login onLogin={() => setLoggedIn(true)} />;

  const sections = [{ id: 'teachers', label: 'Manage Teachers', icon: Users }, { id: 'documents', label: 'Upload Documents', icon: UploadCloud }];

  return (
    <div className="h-full flex flex-col overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-100 dark:border-slate-700 bg-white dark:bg-slate-800 flex items-center justify-between shrink-0 transition-colors">
        <div>
          <h1 className="text-xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
            <span className="bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400 text-xs px-2 py-0.5 rounded font-medium">ADMIN</span>
            Control Panel
          </h1>
          <p className="text-sm text-gray-500 dark:text-slate-400 mt-0.5">Manage teachers and upload documents</p>
        </div>
        <button onClick={() => setLoggedIn(false)} className="text-xs text-gray-400 dark:text-slate-500 hover:text-red-500 transition-colors">Sign Out</button>
      </div>

      <div className="flex flex-1 overflow-hidden">
        <div className="w-48 border-r border-gray-100 dark:border-slate-700 bg-gray-50/50 dark:bg-slate-800/50 p-3 shrink-0">
          {sections.map(({ id, label, icon: Icon }) => (
            <button key={id} onClick={() => setActiveSection(id)}
              className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors mb-1 ${activeSection === id ? 'bg-white dark:bg-slate-700 text-purple-700 dark:text-purple-300 shadow-sm' : 'text-gray-600 dark:text-slate-400 hover:bg-white/70 dark:hover:bg-slate-700/50'}`}>
              <Icon size={16} className={activeSection === id ? 'text-purple-600 dark:text-purple-400' : 'text-gray-400 dark:text-slate-500'} />
              {label}
            </button>
          ))}
        </div>
        <div className="flex-1 p-6 overflow-y-auto bg-white dark:bg-slate-800 transition-colors">
          {activeSection === 'teachers' && <TeacherManager />}
          {activeSection === 'documents' && <DocumentUpload />}
        </div>
      </div>
    </div>
  );
};

export default AdminPanel;
