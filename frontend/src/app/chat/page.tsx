'use client'

import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Sparkles, Loader } from 'lucide-react';
import { chatApi } from '@/lib/api';

export default function ChatPage() {
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hello! I am your AI Co-founder. How can I help you manage your business today?' }
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string | undefined>();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim()) return;
    
    const userMessage = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await chatApi.sendMessage(input, conversationId);
      setConversationId(response.data.conversation_id);
      
      const assistantMessage = {
        role: 'assistant',
        content: response.data.response || 'I\'ve processed your request and coordinated with my agents.'
      };
      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Chat error:', error);
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, I encountered an error processing your request. Please try again.'
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="h-full flex flex-col max-w-4xl mx-auto">
      <div className="flex-1 overflow-y-auto space-y-6 pb-20 pr-4 scrollbar-hide">
        {messages.map((m, i) => (
          <div key={i} className={`flex gap-4 ${m.role === 'user' ? 'flex-row-reverse' : ''}`}>
            <div className={`w-10 h-10 rounded-2xl flex items-center justify-center shrink-0 ${
              m.role === 'assistant' ? 'bg-primary/20 text-primary border border-primary/30' : 'bg-white/10 text-slate-300'
            }`}>
              {m.role === 'assistant' ? <Bot size={20} /> : <User size={20} />}
            </div>
            <div className={`p-4 rounded-2xl max-w-[80%] ${
              m.role === 'assistant' ? 'bg-white/5 border border-white/10' : 'bg-primary text-white'
            }`}>
              <p className="text-sm leading-relaxed">{m.content}</p>
            </div>
          </div>
        ))}
        {isLoading && (
          <div className="flex gap-4">
            <div className="w-10 h-10 rounded-2xl flex items-center justify-center shrink-0 bg-primary/20 text-primary border border-primary/30">
              <Bot size={20} />
            </div>
            <div className="p-4 rounded-2xl bg-white/5 border border-white/10 flex gap-2 items-center">
              <Loader className="animate-spin" size={16} />
              <span className="text-sm text-slate-400">Thinking...</span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="sticky bottom-0 bg-background pt-4 pb-8">
        <div className="relative group">
          <div className="absolute -inset-1 bg-gradient-to-r from-primary to-accent rounded-2xl blur opacity-25 group-focus-within:opacity-50 transition duration-1000"></div>
          <div className="relative flex items-center bg-slate-900 rounded-2xl border border-white/10 pr-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              disabled={isLoading}
              placeholder="Ask your co-founder anything..."
              className="flex-1 bg-transparent border-none focus:ring-0 text-sm p-4 placeholder:text-slate-500 disabled:opacity-50"
            />
            <button 
              onClick={handleSend}
              disabled={isLoading || !input.trim()}
              className="p-2 bg-primary hover:bg-primary/80 disabled:bg-primary/50 text-white rounded-xl transition-colors shadow-lg shadow-primary/20"
            >
              {isLoading ? <Loader className="animate-spin" size={18} /> : <Send size={18} />}
            </button>
          </div>
        </div>
        <div className="flex gap-4 mt-4 justify-center">
          <button className="text-[10px] text-slate-500 hover:text-primary transition-colors flex items-center gap-1 bg-white/5 px-2 py-1 rounded-full border border-white/5">
            <Sparkles size={10} /> Analyze Sales
          </button>
          <button className="text-[10px] text-slate-500 hover:text-primary transition-colors flex items-center gap-1 bg-white/5 px-2 py-1 rounded-full border border-white/5">
            <Sparkles size={10} /> Marketing Strategy
          </button>
          <button className="text-[10px] text-slate-500 hover:text-primary transition-colors flex items-center gap-1 bg-white/5 px-2 py-1 rounded-full border border-white/5">
            <Sparkles size={10} /> Financial Outlook
          </button>
        </div>
      </div>
    </div>
  );
}
