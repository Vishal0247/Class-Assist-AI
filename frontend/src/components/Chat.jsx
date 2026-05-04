import React, { useEffect, useRef, useState } from 'react';
import { Send, Bot, User, Clock, FileText, Wifi, WifiOff } from 'lucide-react';
import { chatWithBot } from '../api';
import ReactMarkdown from 'react-markdown';

const Chat = () => {
  const [messages, setMessages] = useState([
    { id: 1, type: 'ai', text: 'Hello! I am your AI College Assistant. Ask me anything about your **timetable**, **syllabus**, or **teachers**.' }
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [memory, setMemory] = useState({ last_section: null, last_subject: null, last_teacher: null });
  const [isOnline, setIsOnline] = useState(true);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const sendMessage = async (text) => {
    if (!text.trim() || isLoading) return;
    const userMsg = { id: Date.now(), type: 'user', text };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setIsLoading(true);
    try {
      const response = await chatWithBot(text, messages, memory);
      setMessages(prev => [...prev, { id: Date.now() + 1, type: 'ai', text: response.text }]);
      if (response.memory) setMemory(response.memory);
      setIsOnline(true);
    } catch {
      setIsOnline(false);
      setMessages(prev => [...prev, {
        id: Date.now() + 1, type: 'ai',
        text: '⚠️ Could not reach the server. Please make sure the backend is running (`start.bat`).'
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = (e) => { e?.preventDefault(); sendMessage(input); };

  const quickActions = [
    { label: 'My Timetable', query: `Time table of ${memory.last_section || '324KP'}` },
    { label: 'List Teachers', query: `Teachers in section ${memory.last_section || '324KP'}` },
    { label: 'Best Teacher', query: 'Who is the highest rated teacher?' },
  ];

  return (
    <div className="flex flex-col h-full bg-white dark:bg-slate-800 rounded-2xl shadow-sm border border-gray-100 dark:border-slate-700 overflow-hidden transition-colors duration-200">
      {/* Header */}
      <div className="p-4 border-b border-gray-100 dark:border-slate-700 flex items-center justify-between bg-white dark:bg-slate-800">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-purple-100 dark:bg-purple-900/50 flex items-center justify-center">
            <Bot size={20} className="text-purple-600 dark:text-purple-400" />
          </div>
          <div>
            <h2 className="font-semibold text-gray-900 dark:text-white">AI Assistant</h2>
            <p className={`text-xs font-medium flex items-center gap-1 ${isOnline ? 'text-green-500' : 'text-red-400'}`}>
              {isOnline ? <Wifi size={11} /> : <WifiOff size={11} />}
              {isOnline ? 'Connected' : 'Offline'}
            </p>
          </div>
        </div>
        {memory.last_section && (
          <span className="text-xs bg-purple-50 dark:bg-purple-900/40 text-purple-700 dark:text-purple-300 px-2 py-1 rounded-full font-medium">
            Section: {memory.last_section}
          </span>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-5 space-y-5 bg-gray-50/40 dark:bg-slate-900/40">
        {messages.map((msg) => (
          <div key={msg.id} className={`flex gap-3 ${msg.type === 'user' ? 'flex-row-reverse' : ''}`}>
            <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 mt-1 ${
              msg.type === 'user' ? 'bg-gray-200 dark:bg-slate-600' : 'bg-purple-100 dark:bg-purple-900/50'
            }`}>
              {msg.type === 'user'
                ? <User size={15} className="text-gray-600 dark:text-slate-300" />
                : <Bot size={15} className="text-purple-600 dark:text-purple-400" />
              }
            </div>
            <div className={`max-w-[75%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
              msg.type === 'user'
                ? 'bg-purple-600 text-white rounded-tr-none'
                : 'bg-white dark:bg-slate-800 border border-gray-100 dark:border-slate-700 shadow-sm text-gray-800 dark:text-slate-200 rounded-tl-none'
            }`}>
              {msg.type === 'ai'
                ? <div className="prose prose-sm dark:prose-invert max-w-none prose-headings:font-semibold prose-p:my-1 prose-ul:my-1 prose-li:my-0.5"><ReactMarkdown>{msg.text}</ReactMarkdown></div>
                : <p className="whitespace-pre-wrap">{msg.text}</p>
              }
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-full bg-purple-100 dark:bg-purple-900/50 flex items-center justify-center">
              <Bot size={15} className="text-purple-600 dark:text-purple-400" />
            </div>
            <div className="bg-white dark:bg-slate-800 border border-gray-100 dark:border-slate-700 shadow-sm rounded-2xl rounded-tl-none px-5 py-4">
              <div className="flex gap-1.5">
                <div className="w-2 h-2 rounded-full bg-purple-400 animate-bounce"></div>
                <div className="w-2 h-2 rounded-full bg-purple-400 animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                <div className="w-2 h-2 rounded-full bg-purple-400 animate-bounce" style={{ animationDelay: '0.4s' }}></div>
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="p-4 bg-white dark:bg-slate-800 border-t border-gray-100 dark:border-slate-700">
        <div className="flex gap-2 mb-3 flex-wrap">
          {quickActions.map((qa, i) => (
            <button key={i} onClick={() => sendMessage(qa.query)}
              className="text-xs font-medium bg-gray-100 dark:bg-slate-700 hover:bg-purple-50 dark:hover:bg-purple-900/30 hover:text-purple-700 dark:hover:text-purple-300 text-gray-700 dark:text-slate-300 px-3 py-1.5 rounded-full flex items-center gap-1.5 transition-colors">
              {i === 0 ? <Clock size={11} /> : <FileText size={11} />}
              {qa.label}
            </button>
          ))}
        </div>
        <form onSubmit={handleSubmit} className="relative flex items-center">
          <input type="text" value={input} onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about your classes, teachers, or syllabus..."
            className="w-full bg-gray-50 dark:bg-slate-700 border border-gray-200 dark:border-slate-600 text-gray-900 dark:text-slate-100 placeholder-gray-400 dark:placeholder-slate-400 rounded-xl pl-4 pr-12 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-purple-500/20 focus:border-purple-500 transition-all" />
          <button type="submit" disabled={!input.trim() || isLoading}
            className="absolute right-2 p-2 rounded-lg bg-purple-600 text-white hover:bg-purple-700 disabled:opacity-40 disabled:cursor-not-allowed transition-colors">
            <Send size={16} />
          </button>
        </form>
      </div>
    </div>
  );
};

export default Chat;
