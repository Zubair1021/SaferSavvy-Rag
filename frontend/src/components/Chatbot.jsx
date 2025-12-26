import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import { API_ENDPOINTS } from '../config';

const Chatbot = () => {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Hello! I\'m SafarSavvy, your AI assistant for UET transport system. I can help you with route information, schedules, and transport timing. How can I assist you today?',
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [chatHistory, setChatHistory] = useState(() => {
    // Load from localStorage
    const saved = localStorage.getItem('safarsavvy_chat_history');
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        // Convert date strings back to Date objects
        return parsed.map(chat => ({
          ...chat,
          date: new Date(chat.date),
          messages: chat.messages.map(msg => ({
            ...msg,
            timestamp: new Date(msg.timestamp)
          }))
        }));
      } catch (e) {
        console.error('Error loading chat history:', e);
      }
    }
    return [{ id: 1, title: 'New Chat', messages: [], date: new Date() }];
  });
  const [currentChatId, setCurrentChatId] = useState(() => {
    const saved = localStorage.getItem('safarsavvy_current_chat_id');
    return saved ? parseInt(saved) : 1;
  });
  const [searchQuery, setSearchQuery] = useState('');
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [deleteConfirmChatId, setDeleteConfirmChatId] = useState(null);
  const [hoveredChatId, setHoveredChatId] = useState(null);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const sidebarRef = useRef(null);
  const searchInputRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Save chat history to localStorage whenever it changes
  useEffect(() => {
    localStorage.setItem('safarsavvy_chat_history', JSON.stringify(chatHistory));
  }, [chatHistory]);

  // Save current chat ID to localStorage
  useEffect(() => {
    localStorage.setItem('safarsavvy_current_chat_id', currentChatId.toString());
  }, [currentChatId]);

  // Close sidebar on mobile when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (sidebarRef.current && !sidebarRef.current.contains(event.target) && window.innerWidth < 768) {
        setSidebarOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Focus search input when search is opened
  useEffect(() => {
    if (isSearchOpen && searchInputRef.current) {
      searchInputRef.current.focus();
    }
  }, [isSearchOpen]);

  const handleSend = async (e) => {
    e.preventDefault();
    
    if (!input.trim() || isLoading) return;

    const userMessage = {
      role: 'user',
      content: input.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      // Prepare conversation history
      const conversationHistory = messages
        .filter((msg) => msg.role !== 'system')
        .map((msg) => ({
          role: msg.role,
          content: msg.content,
        }));

      const response = await axios.post(API_ENDPOINTS.CHAT, {
        message: userMessage.content,
        conversation_history: conversationHistory,
      });

      const assistantMessage = {
        role: 'assistant',
        content: response.data.response,
        timestamp: new Date(),
        route_info: response.data.route_info,
      };

      const updatedMessages = [...messages, userMessage, assistantMessage];
      setMessages(updatedMessages);
      
      // Update chat history with new messages
      setChatHistory(prev => prev.map(chat => {
        if (chat.id === currentChatId) {
          // Update title if this is first user message
          const newTitle = chat.title === 'New Chat' && userMessage.content.length > 0
            ? (userMessage.content.length > 30 
                ? userMessage.content.substring(0, 30) + '...' 
                : userMessage.content)
            : chat.title;
          return { 
            ...chat, 
            title: newTitle,
            messages: updatedMessages,
            date: new Date() // Update date to most recent activity
          };
        }
        return chat;
      }));
    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage = {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please make sure the backend server is running and try again.',
        timestamp: new Date(),
        isError: true,
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
      inputRef.current?.focus();
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend(e);
    }
  };

  const handleNewChat = () => {
    const newChat = {
      id: Date.now(),
      title: 'New Chat',
      messages: [],
      date: new Date()
    };
    setChatHistory([newChat, ...chatHistory]);
    setCurrentChatId(newChat.id);
    setMessages([{
      role: 'assistant',
      content: 'Hello! I\'m SafarSavvy, your AI assistant for UET transport system. I can help you with route information, schedules, and transport timing. How can I assist you today?',
      timestamp: new Date(),
    }]);
  };

  const handleChatSelect = (chatId) => {
    const chat = chatHistory.find(c => c.id === chatId);
    if (chat) {
      setCurrentChatId(chatId);
      setMessages(chat.messages.length > 0 ? chat.messages : [{
        role: 'assistant',
        content: 'Hello! I\'m SafarSavvy, your AI assistant for UET transport system. I can help you with route information, schedules, and transport timing. How can I assist you today?',
        timestamp: new Date(),
      }]);
      // Close sidebar on mobile after selection
      if (window.innerWidth < 768) {
        setSidebarOpen(false);
      }
    }
  };

  const handleDeleteChat = (chatId, e) => {
    e.stopPropagation(); // Prevent chat selection
    setDeleteConfirmChatId(chatId);
  };

  const confirmDeleteChat = () => {
    if (deleteConfirmChatId) {
      setChatHistory(prev => {
        const filtered = prev.filter(chat => chat.id !== deleteConfirmChatId);
        // If deleted chat was current, switch to first available or create new
        if (deleteConfirmChatId === currentChatId) {
          if (filtered.length > 0) {
            setCurrentChatId(filtered[0].id);
            setMessages(filtered[0].messages.length > 0 ? filtered[0].messages : [{
              role: 'assistant',
              content: 'Hello! I\'m SafarSavvy, your AI assistant for UET transport system. I can help you with route information, schedules, and transport timing. How can I assist you today?',
              timestamp: new Date(),
            }]);
          } else {
            // Create new chat if all deleted
            const newChat = {
              id: Date.now(),
              title: 'New Chat',
              messages: [{
                role: 'assistant',
                content: 'Hello! I\'m SafarSavvy, your AI assistant for UET transport system. I can help you with route information, schedules, and transport timing. How can I assist you today?',
                timestamp: new Date(),
              }],
              date: new Date()
            };
            setCurrentChatId(newChat.id);
            setMessages(newChat.messages);
            return [newChat];
          }
        }
        return filtered;
      });
      setDeleteConfirmChatId(null);
    }
  };

  const cancelDeleteChat = () => {
    setDeleteConfirmChatId(null);
  };

  const handleClearAllChats = () => {
    if (window.confirm('Are you sure you want to delete all chats? This action cannot be undone.')) {
      const newChat = {
        id: Date.now(),
        title: 'New Chat',
        messages: [{
          role: 'assistant',
          content: 'Hello! I\'m SafarSavvy, your AI assistant for UET transport system. I can help you with route information, schedules, and transport timing. How can I assist you today?',
          timestamp: new Date(),
        }],
        date: new Date()
      };
      setChatHistory([newChat]);
      setCurrentChatId(newChat.id);
      setMessages(newChat.messages);
    }
  };

  // Filter chat history based on search query
  const filteredChatHistory = chatHistory.filter(chat =>
    chat.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
    chat.messages.some(msg => 
      msg.content.toLowerCase().includes(searchQuery.toLowerCase())
    )
  );

  const formatTime = (date) => {
    return new Intl.DateTimeFormat('en-US', {
      hour: '2-digit',
      minute: '2-digit',
    }).format(date);
  };

  // Format message content with markdown-like formatting
  const formatMessage = (content) => {
    // Convert markdown-style formatting to HTML with better structure
    let formatted = content
      // Bold text
      .replace(/\*\*(.*?)\*\*/g, '<strong class="font-semibold text-gray-100">$1</strong>')
      // Italic text
      .replace(/\*(.*?)\*/g, '<em class="italic text-gray-300">$1</em>')
      // Headers (## Header)
      .replace(/^###\s+(.+)$/gm, '<h3 class="text-lg font-bold mt-4 mb-2 text-gray-100">$1</h3>')
      .replace(/^##\s+(.+)$/gm, '<h2 class="text-xl font-bold mt-4 mb-3 text-gray-100">$1</h2>')
      // Bullet points (• or -)
      .replace(/^[\s]*[•\-\*]\s+(.+)$/gm, '<li class="ml-4 mb-1.5 text-gray-200">$1</li>')
      // Numbered lists
      .replace(/^\d+\.\s+(.+)$/gm, '<li class="ml-4 mb-1.5 text-gray-200 list-decimal">$1</li>')
      // Double line breaks (paragraphs)
      .replace(/\n\n+/g, '</p><p class="mb-3 text-gray-200">')
      // Single line breaks
      .replace(/\n/g, '<br />');
    
    // Wrap consecutive list items in ul/ol tags
    formatted = formatted.replace(/(<li[^>]*class="[^"]*list-decimal[^"]*".*?<\/li>)/g, '<ol class="list-decimal ml-6 mb-3 space-y-1">$1</ol>');
    formatted = formatted.replace(/(<li[^>]*class="[^"]*"[^>]*>.*?<\/li>)/g, '<ul class="list-disc ml-6 mb-3 space-y-1">$1</ul>');
    
    // Clean up nested ul/ol tags
    formatted = formatted.replace(/<\/ul>\s*<ul[^>]*>/g, '');
    formatted = formatted.replace(/<\/ol>\s*<ol[^>]*>/g, '');
    
    // Wrap in paragraph tags if not already wrapped
    if (!formatted.startsWith('<')) {
      formatted = `<p class="text-gray-200">${formatted}</p>`;
    }
    
    return formatted;
  };

  return (
    <div className="flex h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 text-gray-100 overflow-hidden">
      {/* Sidebar */}
      <div 
        ref={sidebarRef}
        className={`${sidebarOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'} 
          fixed md:relative z-40 w-64 bg-gray-800/95 backdrop-blur-sm border-r border-gray-700 
          flex flex-col h-full transition-transform duration-300 ease-in-out shadow-xl`}
      >
        {/* Sidebar Header */}
        <div className="p-4 border-b border-gray-700">
          <button
            onClick={handleNewChat}
            className="w-full flex items-center gap-3 px-4 py-3 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 rounded-lg text-white font-medium transition-all duration-200 shadow-lg hover:shadow-xl"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            New Chat
          </button>
        </div>

        {/* Navigation Menu */}
        <div className="p-4 border-b border-gray-700 space-y-2">
          <button 
            onClick={() => {
              setIsSearchOpen(!isSearchOpen);
              if (!isSearchOpen) {
                setTimeout(() => searchInputRef.current?.focus(), 100);
              } else {
                setSearchQuery('');
              }
            }}
            className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg transition-colors ${
              isSearchOpen 
                ? 'bg-gray-700/70 text-white' 
                : 'text-gray-300 hover:bg-gray-700/50'
            }`}
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            Search Chats
          </button>
          {isSearchOpen && (
            <div className="px-3 pb-2">
              <input
                ref={searchInputRef}
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search chats..."
                className="w-full px-3 py-2 bg-gray-700/50 border border-gray-600 rounded-lg text-gray-100 placeholder-gray-400 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          )}
          <button 
            onClick={() => {
              setInput('What routes are available?');
              inputRef.current?.focus();
            }}
            className="w-full flex items-center gap-3 px-3 py-2 text-gray-300 hover:bg-gray-700/50 rounded-lg transition-colors text-left"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
            </svg>
            Routes Guide
          </button>
        </div>

        {/* Chat History */}
        <div className="flex-1 overflow-y-auto p-2">
          <div className="flex items-center justify-between px-3 py-2">
            <div className="text-xs font-semibold text-gray-400 uppercase tracking-wider">
              {searchQuery ? `Search Results (${filteredChatHistory.length})` : 'Recent Chats'}
            </div>
            {chatHistory.length > 0 && (
              <button
                onClick={handleClearAllChats}
                className="text-xs text-red-400 hover:text-red-300 transition-colors"
                title="Clear all chats"
              >
                Clear All
              </button>
            )}
          </div>
          <div className="space-y-1">
            {filteredChatHistory.length === 0 && searchQuery ? (
              <div className="px-3 py-4 text-center text-gray-400 text-sm">
                No chats found matching "{searchQuery}"
              </div>
            ) : filteredChatHistory.length === 0 ? (
              <div className="px-3 py-4 text-center text-gray-400 text-sm">
                No chats yet. Start a new conversation!
              </div>
            ) : (
              filteredChatHistory.map((chat) => (
                <div
                  key={chat.id}
                  className="group relative"
                  onMouseEnter={() => setHoveredChatId(chat.id)}
                  onMouseLeave={() => setHoveredChatId(null)}
                >
                  <button
                    onClick={() => handleChatSelect(chat.id)}
                    className={`w-full text-left px-3 py-2.5 rounded-lg transition-colors flex items-center gap-3 ${
                      currentChatId === chat.id
                        ? 'bg-gray-700/70 text-white'
                        : 'text-gray-300 hover:bg-gray-700/50'
                    }`}
                  >
                    <svg className="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                    </svg>
                    <span className="flex-1 truncate text-sm">{chat.title}</span>
                    {hoveredChatId === chat.id && (
                      <button
                        onClick={(e) => handleDeleteChat(chat.id, e)}
                        className="p-1 hover:bg-red-500/20 rounded transition-colors flex-shrink-0"
                        title="Delete chat"
                      >
                        <svg className="w-4 h-4 text-red-400 hover:text-red-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                        </svg>
                      </button>
                    )}
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Sidebar Footer */}
        <div className="p-4 border-t border-gray-700">
          <div className="flex items-center gap-3 px-3 py-2">
            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-indigo-500 flex items-center justify-center">
              <span className="text-sm font-bold">SS</span>
            </div>
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-medium text-white">SafarSavvy</div>
                      <div className="text-xs text-gray-400">Transport Assistant</div>
                    </div>
                    {chatHistory.length > 0 && (
                      <div className="text-xs text-gray-500">
                        {chatHistory.length} {chatHistory.length === 1 ? 'chat' : 'chats'}
                      </div>
                    )}
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col h-full overflow-hidden">
        {/* Top Bar */}
        <div className="bg-gray-800/50 backdrop-blur-sm border-b border-gray-700 px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="md:hidden p-2 hover:bg-gray-700/50 rounded-lg transition-colors"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-indigo-500 flex items-center justify-center">
                <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
                </svg>
              </div>
              <h1 className="text-xl font-bold bg-gradient-to-r from-blue-400 to-indigo-400 bg-clip-text text-transparent">
                SafarSavvy
              </h1>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="hidden md:flex items-center gap-2 px-3 py-1.5 bg-green-500/20 border border-green-500/30 rounded-full">
              <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
              <span className="text-xs font-medium text-green-400">Online</span>
            </div>
            <button 
              onClick={() => setIsSettingsOpen(!isSettingsOpen)}
              className={`p-2 rounded-lg transition-colors ${
                isSettingsOpen 
                  ? 'bg-gray-700/70 text-white' 
                  : 'hover:bg-gray-700/50'
              }`}
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </button>
          </div>
        </div>

        {/* Settings Panel */}
        {isSettingsOpen && (
          <div className="absolute top-16 right-4 bg-gray-800 border border-gray-700 rounded-lg shadow-2xl p-4 z-50 min-w-[280px] animate-fade-in">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-white">Settings</h3>
              <button
                onClick={() => setIsSettingsOpen(false)}
                className="text-gray-400 hover:text-white transition-colors"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            <div className="space-y-3">
              <div>
                <label className="text-sm font-medium text-gray-300 block mb-2">
                  Chat Statistics
                </label>
                <div className="text-sm text-gray-400 space-y-1">
                  <div>Total Chats: {chatHistory.length}</div>
                  <div>Current Chat Messages: {messages.length}</div>
                </div>
              </div>
              <div className="border-t border-gray-700 pt-3">
                <button
                  onClick={handleClearAllChats}
                  className="w-full px-4 py-2 bg-red-600/20 hover:bg-red-600/30 text-red-400 rounded-lg transition-colors text-sm font-medium"
                >
                  Clear All Chats
                </button>
              </div>
              <div className="border-t border-gray-700 pt-3">
                <div className="text-xs text-gray-500">
                  Chat history is saved locally in your browser.
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Delete Confirmation Modal */}
        {deleteConfirmChatId && (
          <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-fade-in">
            <div className="bg-gray-800 border border-gray-700 rounded-lg shadow-2xl p-6 max-w-md w-full animate-fade-in">
              <h3 className="text-lg font-semibold text-white mb-2">Delete Chat</h3>
              <p className="text-gray-300 mb-6">
                Are you sure you want to delete this chat? This action cannot be undone.
              </p>
              <div className="flex gap-3 justify-end">
                <button
                  onClick={cancelDeleteChat}
                  className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-gray-200 rounded-lg transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={confirmDeleteChat}
                  className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6 bg-gradient-to-b from-gray-900 via-gray-800/50 to-gray-900">
          {messages.length === 1 && messages[0].role === 'assistant' ? (
            // Welcome Screen
            <div className="flex flex-col items-center justify-center h-full max-w-2xl mx-auto text-center">
              <div className="w-20 h-20 rounded-full bg-gradient-to-br from-blue-500 to-indigo-500 flex items-center justify-center mb-6 shadow-2xl">
                <svg className="w-10 h-10 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
                </svg>
              </div>
              <h2 className="text-3xl font-bold mb-3 bg-gradient-to-r from-blue-400 to-indigo-400 bg-clip-text text-transparent">
                Welcome to SafarSavvy
              </h2>
              <p className="text-gray-400 mb-8 text-lg">
                Your AI-powered assistant for UET transport system
              </p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 w-full">
                {[
                  'Route 1 schedule',
                  'Bus timings from Ring Road',
                  'Registration process',
                  'Route 5 stops'
                ].map((suggestion, idx) => (
                  <button
                    key={idx}
                    onClick={() => setInput(suggestion)}
                    className="px-4 py-3 bg-gray-700/50 hover:bg-gray-700 border border-gray-600 rounded-lg text-left text-sm text-gray-300 hover:text-white transition-all hover:border-gray-500"
                  >
                    "{suggestion}"
                  </button>
                ))}
              </div>
            </div>
          ) : (
            // Chat Messages
            messages.map((message, index) => (
              <div
                key={index}
                className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'} animate-fade-in max-w-3xl mx-auto`}
              >
                <div
                  className={`max-w-[85%] md:max-w-[75%] rounded-2xl px-5 py-4 shadow-xl transition-all duration-300 ${
                    message.role === 'user'
                      ? 'bg-gradient-to-br from-blue-600 to-indigo-600 text-white'
                      : message.isError
                      ? 'bg-red-900/30 text-red-200 border-2 border-red-700/50'
                      : 'bg-gray-700/70 text-gray-100 border border-gray-600/50 hover:shadow-2xl'
                  }`}
                >
                  <div className="flex items-start gap-3">
                    {message.role === 'assistant' && !message.isError && (
                      <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-indigo-500 flex items-center justify-center flex-shrink-0 shadow-lg">
                        <svg
                          className="w-5 h-5 text-white"
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                          />
                        </svg>
                      </div>
                    )}
                    <div className="flex-1 min-w-0">
                      <div 
                        className="whitespace-pre-wrap break-words"
                        dangerouslySetInnerHTML={{ __html: formatMessage(message.content) }}
                        style={{
                          wordWrap: 'break-word',
                          overflowWrap: 'break-word'
                        }}
                      />
                      {message.route_info && 
                       message.route_info !== 'null' && 
                       message.route_info !== 'undefined' && 
                       message.route_info.trim() !== '' && 
                       message.route_info.startsWith('Route') && (
                        <div className="mt-3 pt-3 border-t border-gray-600/50">
                          <div className="flex items-center gap-2">
                            <svg className="w-4 h-4 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
                            </svg>
                            <span className="text-xs font-semibold text-blue-400 bg-blue-500/20 px-2 py-1 rounded-full border border-blue-500/30">
                              {message.route_info}
                            </span>
                          </div>
                        </div>
                      )}
                      <span className="text-xs opacity-60 block mt-3">
                        {formatTime(message.timestamp)}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}

          {isLoading && (
            <div className="flex justify-start animate-fade-in max-w-3xl mx-auto">
              <div className="bg-gray-700/70 rounded-2xl px-5 py-4 shadow-xl border border-gray-600/50">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-indigo-500 flex items-center justify-center">
                    <svg
                      className="w-5 h-5 text-white animate-spin"
                      fill="none"
                      viewBox="0 0 24 24"
                    >
                      <circle
                        className="opacity-25"
                        cx="12"
                        cy="12"
                        r="10"
                        stroke="currentColor"
                        strokeWidth="4"
                      ></circle>
                      <path
                        className="opacity-75"
                        fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                      ></path>
                    </svg>
                  </div>
                  <span className="text-gray-300 text-sm font-medium">Thinking...</span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="bg-gray-800/80 backdrop-blur-sm border-t border-gray-700 p-4">
          <form onSubmit={handleSend} className="max-w-3xl mx-auto">
            <div className="relative flex items-end gap-3">
              <div className="flex-1 relative">
                <textarea
                  ref={inputRef}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyPress}
                  placeholder="Message SafarSavvy..."
                  rows={1}
                  className="w-full px-5 py-4 pr-12 bg-gray-700/50 border-2 border-gray-600 rounded-2xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all duration-200 text-gray-100 placeholder-gray-400 resize-none max-h-32 overflow-y-auto"
                  disabled={isLoading}
                  style={{ minHeight: '56px' }}
                />
                <button
                  type="button"
                  onClick={() => setInput('')}
                  className={`absolute right-4 top-1/2 -translate-y-1/2 p-1.5 text-gray-400 hover:text-gray-200 transition-colors rounded-lg ${input ? 'opacity-100' : 'opacity-0'}`}
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
              <button
                type="submit"
                disabled={!input.trim() || isLoading}
                className="px-6 py-4 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-2xl hover:from-blue-700 hover:to-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed font-semibold transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-105 disabled:transform-none flex items-center justify-center min-w-[60px]"
              >
                {isLoading ? (
                  <svg
                    className="w-5 h-5 animate-spin"
                    fill="none"
                    viewBox="0 0 24 24"
                  >
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    ></circle>
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                    ></path>
                  </svg>
                ) : (
                  <svg
                    className="w-5 h-5"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
                    />
                  </svg>
                )}
              </button>
            </div>
            <p className="text-xs text-gray-500 text-center mt-3 flex items-center justify-center gap-2">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              Press Enter to send • Shift+Enter for new line
            </p>
          </form>
        </div>
      </div>
    </div>
  );
};

export default Chatbot;
