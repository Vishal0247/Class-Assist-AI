import React, { useState } from 'react';
import { UploadCloud, Save, Search, BookOpen, Calendar } from 'lucide-react';
import { fetchTimetable, saveTimetable, fetchSyllabus, saveSyllabus, extractRawTextFromImage } from '../api';

const toBase64 = (file) => new Promise((resolve, reject) => {
  const reader = new FileReader();
  reader.readAsDataURL(file);
  reader.onload = () => resolve(reader.result.split(',')[1]);
  reader.onerror = reject;
});

const Documents = ({ type }) => {
  const [identifier, setIdentifier] = useState('');
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [statusMsg, setStatusMsg] = useState(null);

  const [searchId, setSearchId] = useState('');
  const [docContent, setDocContent] = useState('');
  const [fetching, setFetching] = useState(false);

  const isTimetable = type === 'timetable';
  const label = isTimetable ? 'Section Code' : 'Subject Name';
  const placeholder = isTimetable ? 'e.g. 324KP' : 'e.g. CSE310';

  const handleFileChange = (e) => {
    const f = e.target.files[0];
    if (f) setFile(f);
  };

  const handleSave = async () => {
    if (!identifier.trim() || !file) {
      setStatusMsg({ type: 'error', text: `Please provide ${label} and a file.` });
      return;
    }
    setUploading(true);
    setStatusMsg({ type: 'info', text: 'Processing document...' });
    try {
      let text = '';
      const isPdf = file.name.toLowerCase().endsWith('.pdf');

      if (isPdf) {
        // Use pdfjsLib or just read text via backend extraction
        // For simplicity: read file as arraybuffer and send to extract_raw_text_from_image won't work
        // Instead we do client-side read via FileReader as text (for txt fallback) or use backend PDF endpoint
        // Best approach: we don't have a PDF text endpoint, so ask user to upload image instead
        // OR we can read as base64 and call extract_raw_text_from_image (only works for images)
        // Let's use a different approach: read as text directly
        text = await file.text().catch(() => '');
        if (!text.trim()) {
          setStatusMsg({ type: 'error', text: 'PDF text could not be read. Please export as a text file or image.' });
          setUploading(false);
          return;
        }
      } else {
        // Image → OCR via backend
        const mimeType = file.name.toLowerCase().endsWith('.png') ? 'image/png' : 'image/jpeg';
        setStatusMsg({ type: 'info', text: 'Extracting text from image using AI...' });
        const b64 = await toBase64(file);
        text = await extractRawTextFromImage(b64, mimeType);
      }

      if (!text.trim()) {
        setStatusMsg({ type: 'error', text: 'Could not extract any text from the file.' });
        setUploading(false);
        return;
      }

      if (isTimetable) {
        await saveTimetable(identifier.trim(), text);
      } else {
        await saveSyllabus(identifier.trim(), text);
      }

      setStatusMsg({ type: 'success', text: `✅ ${isTimetable ? 'Timetable' : 'Syllabus'} saved for "${identifier.trim()}"!` });
      setFile(null);
      setIdentifier('');
    } catch (err) {
      setStatusMsg({ type: 'error', text: `Error: ${err?.response?.data?.detail || err.message}` });
    } finally {
      setUploading(false);
    }
  };

  const handleFetch = async () => {
    if (!searchId.trim()) return;
    setFetching(true);
    setDocContent('');
    try {
      const content = isTimetable ? await fetchTimetable(searchId.trim()) : await fetchSyllabus(searchId.trim());
      setDocContent(content || 'No data found for this identifier.');
    } catch {
      setDocContent('Error fetching document.');
    } finally {
      setFetching(false);
    }
  };

  const msgColors = { success: 'bg-green-50 text-green-700 border-green-200', error: 'bg-red-50 text-red-700 border-red-200', info: 'bg-blue-50 text-blue-700 border-blue-200' };

  return (
    <div className="p-6 max-w-5xl mx-auto h-full overflow-y-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          {isTimetable ? <Calendar size={22} className="text-purple-600" /> : <BookOpen size={22} className="text-purple-600" />}
          {isTimetable ? 'Timetable' : 'Syllabus'} Viewer
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          {isTimetable ? 'Fetch your class schedule by section code.' : 'Fetch syllabus by subject name.'}
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload Panel */}
        <div className="space-y-4">
          <div className="bg-white p-5 rounded-2xl border border-gray-100 shadow-sm">
            <h3 className="font-semibold text-gray-900 mb-4 text-sm">Upload New</h3>

            <input type="text" value={identifier} onChange={e => setIdentifier(e.target.value)}
              placeholder={placeholder}
              className="w-full mb-3 border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-purple-400" />

            <label className="block border-2 border-dashed border-gray-200 rounded-xl p-5 text-center hover:bg-gray-50 hover:border-purple-300 transition-all cursor-pointer">
              <input type="file" accept=".png,.jpg,.jpeg,.txt" onChange={handleFileChange} className="hidden" />
              <UploadCloud className="text-purple-500 mx-auto mb-2" size={22} />
              {file ? (
                <p className="text-sm font-medium text-gray-800 truncate">{file.name}</p>
              ) : (
                <>
                  <p className="text-sm font-medium text-gray-700">Click to upload</p>
                  <p className="text-xs text-gray-400 mt-0.5">PNG, JPG, or TXT</p>
                </>
              )}
            </label>

            {statusMsg && (
              <p className={`mt-3 text-xs p-2 rounded-lg border ${msgColors[statusMsg.type]}`}>{statusMsg.text}</p>
            )}

            <button onClick={handleSave} disabled={uploading}
              className="w-full mt-3 bg-purple-600 hover:bg-purple-700 text-white font-medium py-2.5 rounded-lg text-sm flex items-center justify-center gap-2 disabled:opacity-50 transition-colors">
              <Save size={15} />
              {uploading ? 'Saving...' : `Save ${isTimetable ? 'Timetable' : 'Syllabus'}`}
            </button>
          </div>
        </div>

        {/* View Panel */}
        <div className="lg:col-span-2">
          <div className="bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden flex flex-col">
            <div className="p-4 border-b border-gray-100 bg-gray-50/50">
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
                {isTimetable ? 'View Timetable' : 'View Syllabus'}
              </p>
              <div className="flex gap-2">
                <div className="relative flex-1">
                  <Search size={14} className="absolute left-2.5 top-2 text-gray-400" />
                  <input type="text" value={searchId} onChange={e => setSearchId(e.target.value)}
                    onKeyDown={e => e.key === 'Enter' && handleFetch()}
                    placeholder={isTimetable ? 'Enter section (e.g. 324KP)' : 'Enter subject (e.g. CSE310)'}
                    className="w-full pl-8 pr-3 py-1.5 bg-white border border-gray-200 rounded-lg text-sm focus:outline-none focus:border-purple-400" />
                </div>
                <button onClick={handleFetch} disabled={fetching}
                  className="px-3 py-1.5 bg-purple-600 text-white rounded-lg text-sm hover:bg-purple-700 transition-colors disabled:opacity-50">
                  {fetching ? '...' : 'Fetch'}
                </button>
              </div>
            </div>

            <div className="p-5 min-h-[400px] overflow-y-auto">
              {fetching ? (
                <div className="space-y-2">
                  {[1,2,3,4,5].map(i => <div key={i} className="h-4 bg-gray-100 rounded animate-pulse" style={{ width: `${60 + i*7}%` }} />)}
                </div>
              ) : docContent ? (
                <pre className="text-sm text-gray-700 whitespace-pre-wrap font-mono leading-relaxed">{docContent}</pre>
              ) : (
                <div className="flex flex-col items-center justify-center h-64 text-gray-300">
                  {isTimetable ? <Calendar size={40} /> : <BookOpen size={40} />}
                  <p className="mt-2 text-sm">Enter a {isTimetable ? 'section code' : 'subject name'} to view the document</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Documents;
