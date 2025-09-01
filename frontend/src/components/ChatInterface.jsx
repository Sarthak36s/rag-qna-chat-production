import React, { useState, useReducer, useEffect, useCallback } from "react";
import { useAuth, useUser, UserButton } from "@clerk/clerk-react";
import { useApi } from "../utils/WebHook";
import IndexingModal from "./IndexingModal";
import InputArea from "./InputArea";
import MessageList from "./MessageList";
import TabHeader from "./TabHeader";
import tabReducer from "../utils/TabReducer";
import debounce from "lodash.debounce";

// Icons
const IndexIcon = () => (
  <svg
    xmlns="http://www.w3.org/2000/svg"
    width="12"
    height="12"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
  >
    <path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20" />
  </svg>
);

const CloseIcon = () => (
  <svg
    xmlns="http://www.w3.org/2000/svg"
    width="16"
    height="16"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
  >
    <line x1="18" y1="6" x2="6" y2="18"></line>
    <line x1="6" y1="6" x2="18" y2="18"></line>
  </svg>
);

function ChatInterface() {
  const TotalQuota = 10;
  const [editingTabId, setEditingTabId] = useState(null);
  const [draftTitle, setDraftTitle] = useState('');
  const { makeRequest } = useApi();
  const { signOut } = useAuth();
  const { user } = useUser();
  const [resetEndTime, setResetEndTime] = useState(null);
  const [remainingTime, setRemainingTime] = useState(0);
  const userId = user.id;
  const [quota, setQuota] = useState(null);
  const [indexingModal, setIndexingModal] = useState({
    open: false,
    tabId: null,
  });
  const [isIndexing, setIsIndexing] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [state, dispatch] = useReducer(tabReducer, {
    tabs: [],
    activeTabId: null,
  });
  const [isInitialized, setIsInitialized] = useState(false);
  const { tabs, activeTabId } = state;
  const activeTab = tabs.find((tab) => tab.id === activeTabId);
  const [notification, setNotification] = useState({
  show: false,
  message: "",
  type: "" // 'success' or 'error'
});

  // Start 24hr timer when quota becomes 0
  useEffect(() => {
    if (quota === 0 && !resetEndTime) {
      const endTime = Date.now() + 24 * 60 * 60 * 1000; // 24 hrs from now
      setResetEndTime(endTime);
      localStorage.setItem("resetEndTime", endTime); // persist

      // Save reset time to backend in timezone-aware format
      const saveResetTimeToBackend = async () => {
        try {
          const resetTimeISO = new Date(endTime).toISOString();
          await makeRequest("saveresettime", {
            method: "POST",
            body: JSON.stringify({ reset_time: resetTimeISO }),
          });
          console.log("Reset time saved to backend:", resetTimeISO);
        } catch (error) {
          console.error("Failed to save reset time to backend:", error);
        }
      };

      saveResetTimeToBackend();
    }
  }, [quota, resetEndTime, makeRequest]);

  // Load saved resetEndTime on refresh
  useEffect(() => {
    const saved = localStorage.getItem("resetEndTime");
    if (saved) setResetEndTime(Number(saved));
  }, []);

  // Load reset time from backend when user first logs in
  useEffect(() => {
    const loadResetTimeFromBackend = async () => {
      if (!userId || resetEndTime) return; // Skip if already loaded or no user

      try {
        const response = await makeRequest("getresettime");
        if (response.has_reset_time && response.reset_time) {
          const backendResetTime = new Date(response.reset_time).getTime();
          const now = Date.now();

          // Only use backend time if it's in the future
          if (backendResetTime > now) {
            setResetEndTime(backendResetTime);
            localStorage.setItem("resetEndTime", backendResetTime.toString());
            console.log("Reset time loaded from backend:", response.reset_time);
          }
        }
      } catch (error) {
        console.error("Failed to load reset time from backend:", error);
      }
    };

    loadResetTimeFromBackend();
  }, [userId, resetEndTime, makeRequest]);

  // Run countdown
  useEffect(() => {
    if (!resetEndTime) return;

    const interval = setInterval(() => {
      const diff = resetEndTime - Date.now();

      if (diff <= 0) {
        clearInterval(interval);
        setRemainingTime(0);

        // 🔹 Call API when 24hrs complete
        fetch("/api/reset-quota", { method: "POST" })
          .then((res) => res.json())
          .then((data) => {
            console.log("Quota reset:", data);
            localStorage.removeItem("resetEndTime");
            setResetEndTime(null);
          })
          .catch((error) => {
            console.error("Failed to reset quota:", error);
            // Still clear local state even if API call fails
            localStorage.removeItem("resetEndTime");
            setResetEndTime(null);
          });
      } else {
        setRemainingTime(diff);
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [resetEndTime]);


  // 
  useEffect(() => {
  if (notification.show) {
    const timer = setTimeout(() => {
      setNotification({ ...notification, show: false });
    }, 5000);
    return () => clearTimeout(timer);
  }
}, [notification]);

  // Use debounced save function
  const saveChatState = useCallback(
    debounce(async (state) => {
      if (!userId) return;

      // Prepare sanitized state without input values
      const stateToSave = {
        tabs: state.tabs.map(({ inputValue, ...rest }) => rest),
        activeTabId: state.activeTabId,
      };

      try {
        await makeRequest("tabs/save", {
          method: "POST",
          body: JSON.stringify(stateToSave),
        });
      } catch (error) {
        console.error("Save failed, using localStorage fallback");
        localStorage.setItem(
          `chatState_${userId}`,
          JSON.stringify(stateToSave)
        );
      }
    }, 1000),
    [makeRequest, userId]
  );

  // Save effect with optimized dependencies
  useEffect(() => {
    if (isInitialized) {
      saveChatState(state);
    }
  }, [state.tabs, state.activeTabId, isInitialized]); // Only important changes

  // Load chat state from backend or fallback to localStorage
  const loadChatState = useCallback(async () => {
    try {
      const backendState = await makeRequest("tabs/load");
      // Validate backend response structure
      if (backendState?.tabs && backendState.activeTabId !== undefined) {
        // Cache in localStorage for future fallback
        localStorage.setItem(
          `chatState_${user.id}`,
          JSON.stringify(backendState)
        );
        return backendState;
      }
    } catch (error) {
      console.warn("Backend load failed, trying localStorage:", error);
    }
    // Fallback to localStorage if backend fails or returns invalid data
    const savedState = localStorage.getItem(`chatState_${user.id}`);
    if (savedState) {
      try {
        const parsedState = JSON.parse(savedState);
        if (parsedState.tabs && parsedState.activeTabId !== undefined) {
          return parsedState;
        }
      } catch (parseError) {
        console.error("Failed to parse localStorage state:", parseError);
      }
    }
    // Return default state if all else fails
    return { tabs: [], activeTabId: null };
  }, [makeRequest, userId]);

  // 3. Fix initialization effect
  useEffect(() => {
    // Only run for authenticated users
    if (!user) {
      setIsLoading(false);
      setIsInitialized(true);
      return;
    }
    const initialize = async () => {
      try {
        const loadedState = await loadChatState();

        // Filter out inputValue from loaded state
        const sanitizedState = {
          ...loadedState,
          tabs: loadedState.tabs.map(({ inputValue, ...rest }) => rest),
        };

        dispatch({ type: "INITIALIZE", data: sanitizedState });

        // Fetch quota directly instead of separate function
        const quotaData = await makeRequest("quota2");
        // Backend returns { user_id, quota_limit }
        setQuota(quotaData.quota_limit);
      } catch (error) {
        console.error("Initialization error:", error);
      } finally {
        setIsLoading(false);
        setIsInitialized(true);
      }
    };

    if (userId) {
      initialize();
    } else {
      setIsLoading(false);
      setIsInitialized(true);
    }
  }, [userId]); // Only depends on userId

  // Create new tab
  const createNewTab = useCallback(async () => {
    try {
      const { tab_id } = await makeRequest("tabs/create", { method: "POST" });

      const newTab = {
        id: tab_id,
        title: "New Chat",
        messages: [],
        inputValue: "",
        collectionId: `${userId}_${tab_id}`,
        indexedUrls: [],
      };

      dispatch({ type: "ADD_TAB", tab: newTab });
    } catch (error) {
      console.error("Tab creation error:", error);
    }
  }, [makeRequest]);

  // indexUrlForTab function
  const indexUrlForTab = useCallback(
    async (tabId, url) => {
      try {
        setIsIndexing(true);
        const currentTab = state.tabs.find((t) => t.id === tabId);
        const currentUrls = currentTab?.indexedUrls || [];

        const response = await makeRequest(`tabs/${tabId}/index`, {
          method: "POST",
          body: JSON.stringify({ url }),
        });

        console.log("Index response:", response);

        if (response.status === "success") {
          // Show success message
          setNotification({
            show: true,
            message: response.message,
            type: "success"
          });
          
          // Update tab only on success
          dispatch({
            type: "UPDATE_TAB",
            tabId,
            updates: {
              indexedUrls: [...currentUrls, url],
            },
          });
        } else {
          // Show error message from backend
          setNotification({
            show: true,
            message: response.message,
            type: "error"
          });
        }
      } catch (error) {
        console.error("Indexing error:", error);
        // Show network error message
        setNotification({
          show: true,
          message: "Network error occurred while indexing",
          type: "error"
        });
      } finally {
        setIsIndexing(false);
        setIndexingModal({ open: false, tabId: null });
      }
    },
    [makeRequest, state.tabs]
  );

  // Send message with streaming
  const sendMessage = useCallback(
    async (tabId, message) => {
      const tab = tabs.find((t) => t.id === tabId);
      if (!tab) return;

      // Add user message to UI immediately
      const userMessageId = Date.now();
      dispatch({
        type: "SEND_MESSAGE",
        tabId,
        message: {
          id: userMessageId,
          text: message,
          sender: "user",
          timestamp: new Date(),
        },
      });

      // Create placeholder for AI message
      const aiMessageId = Date.now() + 1;
      dispatch({
        type: "SEND_MESSAGE",
        tabId,
        message: {
          id: aiMessageId,
          text: "",
          sender: "ai",
          timestamp: new Date(),
          isLoading: true, // Mark as streaming
        },
      });

      try {
        // Connect to WebSocket
        const ws = new WebSocket(
          `ws://localhost:8000/api/async_chat/${tab.collectionId}`
        );

        // Mark as streaming started
        dispatch({
          type: "START_STREAMING",
          tabId,
          messageId: aiMessageId,
        });

        ws.onopen = () => {
          // Send user message when connection opens
          ws.send(
            JSON.stringify({
              message,
              history: tab.messages
                .filter((m) => m.id !== userMessageId) // Exclude current message
                .map((m) => ({
                  role: m.sender,
                  content: m.text,
                  timestamp: m.timestamp,
                })),
            })
          );
        };

        ws.onmessage = async (event) => {
          const data = JSON.parse(event.data);
          // Update message with streaming chunk
          if (data.chunk) {
            dispatch({
              type: "UPDATE_MESSAGE",
              tabId,
              messageId: aiMessageId,
              chunk: data.chunk,
            });
          }
          // Finalize on done
          if (data.done) {
            dispatch({
              type: "FINISH_STREAMING",
              tabId,
              messageId: aiMessageId,
            });
            ws.close();
            const quotaData = await makeRequest("quota2");
            setQuota(quotaData.quota_limit);
          }
        };

        ws.onerror = (error) => {
          console.error("WebSocket error:", error);
          dispatch({
            type: "UPDATE_MESSAGE",
            tabId,
            messageId: aiMessageId,
            chunk: "\n\n[Connection error]",
          });
          dispatch({
            type: "FINISH_STREAMING",
            tabId,
            messageId: aiMessageId,
          });
          ws.close();
        };

        ws.onclose = () => {
          // Finalize if not already done
          dispatch({
            type: "FINISH_STREAMING",
            tabId,
            messageId: aiMessageId,
          });
        };
      } catch (error) {
        // Fallback to static response
        dispatch({
          type: "UPDATE_MESSAGE",
          tabId,
          messageId: aiMessageId,
          chunk: "Sorry, I encountered an error. Please try again.",
        });
        dispatch({
          type: "FINISH_STREAMING",
          tabId,
          messageId: aiMessageId,
        });
      }
    },
    [makeRequest, tabs]
  );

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
      {editingTabId === tab.id ? (
        <input
          value={draftTitle}
          onChange={(e) => setDraftTitle(e.target.value)}
          onBlur={() => {
            const newTitle = draftTitle.trim();
            if (newTitle) {
              dispatch({
                type: "RENAME_TAB",
                tabId: tab.id,
                title: newTitle
              });
            }
            setEditingTabId(null);
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              const newTitle = draftTitle.trim();
              if (newTitle) {
                dispatch({
                  type: "RENAME_TAB",
                  tabId: tab.id,
                  title: newTitle
                });
              }
              setEditingTabId(null);
            } else if (e.key === "Escape") {
              setEditingTabId(null);
            }
          }}
          autoFocus
          className="flex-1 bg-gray-700 text-white border border-gray-600 rounded px-1"
        />
      ) : (
        <>
          <span
            onDoubleClick={() => {
              setEditingTabId(tab.id);
              setDraftTitle(tab.title);
            }}
            className="truncate mr-2 cursor-text"
          >
            {tab.title}
          </span>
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
        </>
      )}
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

  const formatTime = (ms) => {
    const totalSeconds = Math.floor(ms / 1000);
    const hrs = String(Math.floor(totalSeconds / 3600)).padStart(2, "0");
    const mins = String(Math.floor((totalSeconds % 3600) / 60)).padStart(
      2,
      "0"
    );
    const secs = String(totalSeconds % 60).padStart(2, "0");
    return `${hrs}:${mins}:${secs}`;
  };

  return (
    <div className="flex h-screen bg-gray-900 text-white">
      {/* Sidebar */}
      <div className="w-64 bg-gray-950 border-r border-gray-700 flex flex-col">
        <div className="p-4">
          <button
            onClick={createNewTab}
            className="w-full bg-blue-600 hover:bg-blue-700 text-white py-2.5 px-4 rounded-lg flex items-center justify-center gap-2 transition-colors"
          >
            <span>+New Chat</span>
          </button>
        </div>

        <div className="flex-1 overflow-y-auto">
          {tabs.map((tab) => (
            <div
              key={tab.id}
              className={`p-3 border-b border-gray-800 cursor-pointer hover:bg-gray-900 transition-colors ${
                activeTabId === tab.id ? "bg-gray-800" : ""
              }`}
              onClick={() =>
                dispatch({ type: "SET_ACTIVE_TAB", tabId: tab.id })
              }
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
            Quota:{" "}
            {Number.isFinite(quota) ? `${quota}/${TotalQuota}` : "Loading..."}
          </div>
          <div className="mt-2 w-full bg-gray-800 rounded-full h-2">
            <div
              className="bg-blue-600 h-2 rounded-full"
              style={{
                width: Number.isFinite(quota)
                  ? `${(quota / TotalQuota) * 100}%`
                  : "0%",
              }}
            ></div>
          </div>
          <div>
            {quota === 0 && resetEndTime ? (
              <p>Reset in: {formatTime(remainingTime)}</p>
            ) : (
              <p>Quota available: {quota}</p>
            )}
          </div>

          <div className="mt-4 pt-4 border-t border-gray-800">
            {user ? (
              <div className="space-y-2">
                <div className="text-sm">
                  Signed in as <UserButton />
                  <span className="font-medium">
                    {user.fullName || user.username}
                  </span>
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
                  onClick={() => (window.location.href = "/sign-in")}
                  className="w-full text-left px-3 py-2 text-sm text-blue-400 hover:bg-gray-800 rounded transition-colors"
                >
                  Sign In
                </button>
                <button
                  onClick={() => (window.location.href = "/sign-up")}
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
              onIndexClick={() =>
                setIndexingModal({ open: true, tabId: activeTab.id })
              }
            />

            <MessageList messages={activeTab.messages} />

            <InputArea
              value={activeTab.inputValue || ""}
              onChange={(value) =>
                dispatch({
                  type: "UPDATE_TAB",
                  tabId: activeTab.id,
                  updates: { inputValue: value },
                })
              }
              onSend={() =>
                sendMessage(activeTab.id, activeTab.inputValue || "")
              }
              disabled={isIndexing}
            />
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center">
              <div className="text-5xl mb-4">🤖</div>
              <h2 className="text-2xl font-bold mb-2">
                Welcome to Rag
              </h2>
              <p className="text-gray-400 max-w-md">
                Create a new chat to start a conversation. Index web content to
                enhance AI responses with contextual information.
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
      {notification.show && (
  <div className={`notification ${notification.type}`}>
    <span>{notification.message}</span>
    <button onClick={() => setNotification({ ...notification, show: false })}>
      ×
    </button>
  </div>
)}
    </div>
  );
}

export default ChatInterface;
