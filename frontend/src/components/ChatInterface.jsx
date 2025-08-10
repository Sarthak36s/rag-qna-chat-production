import React, { useState, useReducer, useEffect, useCallback } from "react";
import { useAuth, useUser } from "@clerk/clerk-react";
import { useApi } from "../utils/WebHook";


// Icons
const IndexIcon = () => (
  <svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20" />
  </svg>
);

const CloseIcon = () => (
  <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <line x1="18" y1="6" x2="6" y2="18"></line>
    <line x1="6" y1="6" x2="18" y2="18"></line>
  </svg>
);

const SendIcon = () => (
  <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <line x1="22" y1="2" x2="11" y2="13"></line>
    <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
  </svg>
);

// Tab reducer for state management
const tabReducer = (state, action) => {
  let newState;
  
  switch (action.type) {
    case "INITIALIZE":
      return action.data;
      
    case "ADD_TAB":
      newState = {
        ...state,
        tabs: [...state.tabs, action.tab],
        activeTabId: action.tab.id
      };
      break;
      
    case "CLOSE_TAB": {
      const newTabs = state.tabs.filter(tab => tab.id !== action.tabId);
      const newActiveTabId = state.activeTabId === action.tabId 
        ? newTabs.length > 0 ? newTabs[newTabs.length - 1].id : null
        : state.activeTabId;
      newState = {
        ...state,
        tabs: newTabs,
        activeTabId: newActiveTabId
      };
      break;
    }
    
    case "SET_ACTIVE_TAB":
      newState = {
        ...state,
        activeTabId: action.tabId
      };
      break;
      
    case "UPDATE_TAB": {
      newState = {
        ...state,
        tabs: state.tabs.map(tab => 
          tab.id === action.tabId 
            ? { ...tab, ...action.updates }
            : tab
        )
      };
      break;
    }
    
    case "SEND_MESSAGE": {
      newState = {
        ...state,
        tabs: state.tabs.map(tab => 
          tab.id === action.tabId 
            ? { 
                ...tab, 
                messages: [...tab.messages, action.message],
                inputValue: ""
              }
            : tab
        )
      };
      break;
    }
    
    case "RENAME_TAB": {
      newState = {
        ...state,
        tabs: state.tabs.map(tab =>
          tab.id === action.tabId
            ? { ...tab, title: action.title }
            : tab
        )
      };
      break;
    }
    
    default:
      return state;
  }
  
  return newState;
};

// Tab Header Component
const TabHeader = ({ tab, onIndexClick }) => (
  <div className="bg-gray-800 px-4 py-3 border-b border-gray-700 flex items-center justify-between">
    <div className="flex items-center">
      <span className="font-medium truncate max-w-xs">{tab.title}</span>
      <span className="ml-2 text-xs bg-blue-900 text-blue-200 px-2 py-1 rounded">
        {tab.indexedUrls?.length || 0} URLs indexed
      </span>
    </div>
    <button 
      onClick={onIndexClick}
      className="ml-2 p-1.5 text-sm bg-gray-700 rounded-md hover:bg-gray-600 transition-colors"
      title="Index URL"
    >
      <IndexIcon />
    </button>
  </div>
);

// Message List Component
const MessageList = ({ messages }) => (
  <div className="flex-1 overflow-y-auto p-4 space-y-6">
    {messages.length === 0 ? (
      <div className="flex flex-col items-center justify-center h-full text-gray-500">
        <div className="text-2xl mb-2">💬</div>
        <p>Start a conversation</p>
        <p className="text-sm mt-1">Indexed content will appear in context</p>
      </div>
    ) : (
      messages.map(message => (
        <div 
          key={message.id} 
          className={`flex ${message.sender === 'user' ? 'justify-end' : 'justify-start'}`}
        >
          <div 
            className={`max-w-3xl px-4 py-3 rounded-lg ${
              message.sender === 'user' 
                ? 'bg-blue-600 text-white' 
                : 'bg-gray-800 text-gray-100'
            }`}
          >
            <div className="whitespace-pre-wrap">{message.text}</div>
            <div className="text-xs opacity-70 mt-1">
              {/*{message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}*/}
            </div>
          </div>
        </div>
      ))
    )}
  </div>
);

// Input Area Component
const InputArea = ({ value, onChange, onSend, disabled }) => {
  const handleSubmit = (e) => {
    e.preventDefault();
    if (value.trim() && !disabled) {
      onSend();
    }
  };

  return (
    <div className="border-t border-gray-700 p-4">
      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="Message ChatGPT..."
          className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
          disabled={disabled}
        />
        <button
          type="submit"
          disabled={!value.trim() || disabled}
          className="bg-blue-600 hover:bg-blue-700 disabled:bg-blue-900 disabled:opacity-50 text-white rounded-lg px-4 py-3 transition-colors"
        >
          <SendIcon />
        </button>
      </form>
      <div className="text-xs text-gray-500 mt-2 text-center">
        ChatGPT can make mistakes. Consider checking important information.
      </div>
    </div>
  );
};

// Indexing Modal Component
const IndexingModal = ({ onClose, onSubmit }) => {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!url.trim()) return;
    
    setLoading(true);
    await onSubmit(url);
    setLoading(false);
    setUrl("");
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-gray-800 rounded-lg w-full max-w-md p-6">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-medium">Index Web Content</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-white">
            <CloseIcon />
          </button>
        </div>
        <form onSubmit={handleSubmit}>
          <div className="mb-4">
            <label className="block text-sm font-medium mb-2">Enter URL to index</label>
            <input
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://example.com"
              className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              required
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 border border-gray-600 rounded hover:bg-gray-700 transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-900 rounded transition-colors flex items-center"
            >
              {loading ? (
                <>
                  <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  Indexing...
                </>
              ) : "Index URL"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

function ChatInterface() {
  const { makeRequest } = useApi();
  const { signOut } = useAuth();
  const { user } = useUser();
  
  const [quota, setQuota] = useState(null);
  const [indexingModal, setIndexingModal] = useState({ open: false, tabId: null });
  const [isIndexing, setIsIndexing] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  
  const [state, dispatch] = useReducer(tabReducer, { tabs: [], activeTabId: null });
  const [isInitialized, setIsInitialized] = useState(false);

  const { tabs, activeTabId } = state;
  const activeTab = tabs.find(tab => tab.id === activeTabId);

// Save chat state to backend with user-specific storage
const saveChatState = useCallback(async (state) => {
  try {
    if (user) {
      // Save to backend
      await makeRequest("tabs/save", {
        method: "POST",
        body: JSON.stringify(state)
      });
      
      // Also save to localStorage as fallback
      localStorage.setItem(`chatState_${user.id}`, JSON.stringify(state));
    } else {
      // Save to localStorage for unauthenticated users
      localStorage.setItem('chatState_guest', JSON.stringify(state));
    }
  } catch (error) {
    console.error("Failed to save chat state:", error);
    
    // Fallback to localStorage if backend fails
    if (user) {
      localStorage.setItem(`chatState_${user.id}`, JSON.stringify(state));
    } else {
      localStorage.setItem('chatState_guest', JSON.stringify(state));
    }
  }
}, [makeRequest, user]);

// Load chat state from backend or fallback to localStorage
const loadChatState = useCallback(async () => {
  try {
    if (user) {
      try {
        // First try to load from backend
        const state = await makeRequest("tabs/load");
        
        // Validate state structure
        if (state && state.tabs && state.activeTabId !== undefined) {
          // Update localStorage with fresh state
          localStorage.setItem(`chatState_${user.id}`, JSON.stringify(state));
          return state;
        }
      } catch (error) {
        console.warn("Failed to load from backend, falling back to localStorage");
      }
      
      // Fallback to localStorage if backend fails
      const savedState = localStorage.getItem(`chatState_${user.id}`);
      if (savedState) {
        return JSON.parse(savedState);
      }
    } else {
      // Load guest state from localStorage
      const savedState = localStorage.getItem('chatState_guest');
      if (savedState) {
        return JSON.parse(savedState);
      }
    }
    
    // Return default state if nothing found
    return { tabs: [], activeTabId: null };
  } catch (error) {
    console.error("Failed to load chat state:", error);
    return { tabs: [], activeTabId: null };
  }
}, [makeRequest, user]);

  // Initialize state
  useEffect(() => {
    const initialize = async () => {
      try {
        const loadedState = await loadChatState();
        dispatch({ type: "INITIALIZE", data: loadedState });
        await fetchQuota();
      } catch (error) {
        console.error("Initialization error:", error);
      } finally {
        setIsLoading(false);
        setIsInitialized(true);
      }
    };

    if (user) {
      initialize();
    } else {
      setIsLoading(false); 
      setIsInitialized(true);
    }
  }, [user, loadChatState]);

  // Save state whenever it changes
  useEffect(() => {
    if (isInitialized && (tabs.length > 0 || activeTabId !== null)) {
      saveChatState(state);
    }
  }, [state, saveChatState, isInitialized]);

  // Fetch user quota
  const fetchQuota = useCallback(async () => {
    try {
      const data = await makeRequest("quota2");
      setQuota(data);
    } catch (error) {
      console.error("Quota fetch error:", error);
    }
  }, [makeRequest]);

  // Create new tab
  const createNewTab = useCallback(async () => {
    try {
      const { tab_id } = await makeRequest("tabs/create", { method: "POST" });
      
      const newTab = {
        id: tab_id,
        title: "New Chat",
        messages: [],
        inputValue: "",
        collectionId: tab_id,
        indexedUrls: []
      };
      
      dispatch({ type: "ADD_TAB", tab: newTab });
    } catch (error) {
      console.error("Tab creation error:", error);
    }
  }, [makeRequest]);

  // Index URL
  const indexUrlForTab = useCallback(async (tabId, url) => {
    try {
      setIsIndexing(true);
      await makeRequest(`tabs/${tabId}/index`, {
        method: "POST",
        body: JSON.stringify({ url })
      });
      
      dispatch({
        type: "UPDATE_TAB",
        tabId,
        updates: {
          indexedUrls: [...(activeTab?.indexedUrls || []), url]
        }
      });
    } catch (error) {
      console.error("Indexing error:", error);
    } finally {
      setIsIndexing(false);
      setIndexingModal({ open: false, tabId: null });
    }
  }, [makeRequest, activeTab]);

  // Send message (with actual API call)
  const sendMessage = useCallback(async (tabId, message) => {
    const tab = tabs.find(t => t.id === tabId);
    if (!tab) return;

    // Add user message to UI immediately
    dispatch({
      type: "SEND_MESSAGE",
      tabId,
      message: {
        id: Date.now(),
        text: message,
        sender: "user",
        timestamp: new Date()
      }
    });

    try {
      // Get AI response from backend
      const response = await makeRequest(`async_chat/${tab.collectionId}`, {
        method: "POST",
        body: JSON.stringify({
          message,
          collection_id: tab.collectionId
        })
      });

      dispatch({
        type: "SEND_MESSAGE",
        tabId,
        message: {
          id: Date.now() + 1,
          text: response.answer,
          sender: "ai",
          timestamp: new Date()
        }
      });
    } catch (error) {
      console.error("Error sending message:", error);
      
      dispatch({
        type: "SEND_MESSAGE",
        tabId,
        message: {
          id: Date.now() + 1,
          text: "Sorry, I encountered an error. Please try again.",
          sender: "ai",
          timestamp: new Date()
        }
      });
    }
  }, [makeRequest, tabs]);

  // Initialize with a default tab if none exists
  useEffect(() => {
    if (isInitialized && tabs.length === 0) {
      createNewTab();
    }
  }, [tabs.length, createNewTab, isInitialized]);

  // Render tab header with controls
  const renderTabHeader = (tab) => (
    <div className="flex items-center justify-between w-full">
      <div className="flex items-center truncate">
        <span className="truncate mr-2">{tab.title}</span>
        <button 
          onClick={(e) => {
            e.stopPropagation();
            setIndexingModal({ open: true, tabId: tab.id });
          }}
          className="ml-1 p-1 text-xs bg-gray-700 rounded hover:bg-gray-600 transition-colors"
          title="Index URL"
        >
          <IndexIcon />
        </button>
      </div>
      <button 
        onClick={(e) => {
          e.stopPropagation();
          dispatch({ type: "CLOSE_TAB", tabId: tab.id });
        }}
        className="p-1 text-gray-400 hover:text-white hover:bg-gray-700 rounded"
      >
        <CloseIcon />
      </button>
    </div>
  );

  // Show loading state
  if (isLoading || !isInitialized) {
    return (
      <div className="flex h-screen bg-gray-900 text-white items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
          <p>Loading your chat history...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-screen bg-gray-900 text-white">
      {/* Sidebar */}
      <div className="w-64 bg-gray-950 border-r border-gray-700 flex flex-col">
        <div className="p-4">
          <button 
            onClick={createNewTab} 
            className="w-full bg-blue-600 hover:bg-blue-700 text-white py-2.5 px-4 rounded-lg flex items-center justify-center gap-2 transition-colors"
          >
            <span>+ New Chat</span>
          </button>
        </div>
        
        <div className="flex-1 overflow-y-auto">
          {tabs.map(tab => (
            <div 
              key={tab.id} 
              className={`p-3 border-b border-gray-800 cursor-pointer hover:bg-gray-900 transition-colors ${
                activeTabId === tab.id ? 'bg-gray-800' : ''
              }`}
              onClick={() => dispatch({ type: "SET_ACTIVE_TAB", tabId: tab.id })}
            >
              {renderTabHeader(tab)}
              <div className="text-xs text-gray-500 mt-1 truncate">
                {tab.indexedUrls?.length || 0} URLs indexed
              </div>
            </div>
          ))}
        </div>
        
        <div className="p-4 border-t border-gray-800">
          <div className="text-sm text-gray-400">
            Quota: {quota ? `${quota.used}/${quota.limit}` : 'Loading...'}
          </div>
          <div className="mt-2 w-full bg-gray-800 rounded-full h-2">
            <div 
              className="bg-blue-600 h-2 rounded-full" 
              style={{ width: quota ? `${(quota.used / quota.limit) * 100}%` : '0%' }}
            ></div>
          </div>
          
          <div className="mt-4 pt-4 border-t border-gray-800">
            {user ? (
              <div className="space-y-2">
                <div className="text-sm">
                  Signed in as <span className="font-medium">{user.fullName || user.username}</span>
                </div>
                <button
                  onClick={() => signOut()}
                  className="w-full text-left px-3 py-2 text-sm text-gray-300 hover:bg-gray-800 rounded transition-colors"
                >
                  Sign Out
                </button>
              </div>
            ) : (
              <div className="space-y-2">
                <button
                  onClick={() => window.location.href = '/sign-in'}
                  className="w-full text-left px-3 py-2 text-sm text-blue-400 hover:bg-gray-800 rounded transition-colors"
                >
                  Sign In
                </button>
                <button
                  onClick={() => window.location.href = '/sign-up'}
                  className="w-full text-left px-3 py-2 text-sm text-blue-400 hover:bg-gray-800 rounded transition-colors"
                >
                  Create Account
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {activeTab ? (
          <>
            <TabHeader 
              tab={activeTab} 
              onIndexClick={() => setIndexingModal({ open: true, tabId: activeTab.id })}
            />
            
            <MessageList messages={activeTab.messages} />
            
            <InputArea
              value={activeTab.inputValue || ""}
              onChange={value => dispatch({
                type: "UPDATE_TAB",
                tabId: activeTab.id,
                updates: { inputValue: value }
              })}
              onSend={() => sendMessage(activeTab.id, activeTab.inputValue || "")}
              disabled={isIndexing}
            />
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center">
              <div className="text-5xl mb-4">🤖</div>
              <h2 className="text-2xl font-bold mb-2">Welcome to ChatGPT Clone</h2>
              <p className="text-gray-400 max-w-md">
                Create a new chat to start a conversation. Index web content to enhance AI responses with contextual information.
              </p>
              <button 
                onClick={createNewTab}
                className="mt-6 bg-blue-600 hover:bg-blue-700 text-white py-2 px-6 rounded-lg transition-colors"
              >
                Create New Chat
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Indexing Modal */}
      {indexingModal.open && (
        <IndexingModal
          onClose={() => setIndexingModal({ open: false, tabId: null })}
          onSubmit={(url) => indexUrlForTab(indexingModal.tabId, url)}
        />
      )}
    </div>
  );
}

export default ChatInterface;