import React, { useCallback, useEffect, useState } from "react";
import { api, clearAuthSession, getStoredAdminUser, getStoredToken } from "./api/client";
import AdminDashboard from "./components/AdminDashboard";
import AdminLoginModal from "./components/AdminLoginModal";
import ChatInterface from "./components/ChatInterface";
import LandingPage from "./components/LandingPage";
import Sidebar from "./components/Sidebar";

export default function App() {
  const [view, setView] = useState("landing"); // "landing" | "chat" | "admin"
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [health, setHealth] = useState(null);
  const [publicDocuments, setPublicDocuments] = useState([]);
  const [conversations, setConversations] = useState([]);

  const [activeConversationId, setActiveConversationId] = useState(null);
  const [activeConversationTitle, setActiveConversationTitle] = useState("");
  const [messages, setMessages] = useState([]);
  const [isLoadingChat, setIsLoadingChat] = useState(false);
  const [chatError, setChatError] = useState("");
  const [lastFailedQuestion, setLastFailedQuestion] = useState("");

  const [adminUser, setAdminUser] = useState(() =>
    getStoredToken() ? getStoredAdminUser() : ""
  );
  const [loginModalOpen, setLoginModalOpen] = useState(false);

  const refreshSidebarData = useCallback(async () => {
    try {
      const [healthData, docsData, convsData] = await Promise.all([
        api.getHealth().catch(() => null),
        api.listDocuments(false).catch(() => []),
        api.listConversations().catch(() => []),
      ]);
      if (healthData) setHealth(healthData);
      setPublicDocuments(docsData);
      setConversations(convsData);
    } catch {
      // Handled per-request
    }
  }, []);

  useEffect(() => {
    refreshSidebarData();
  }, [refreshSidebarData]);

  // Verify stored JWT session on startup
  useEffect(() => {
    if (!getStoredToken()) return;
    api
      .getAdminProfile()
      .then((profile) => setAdminUser(profile.username))
      .catch(() => {
        clearAuthSession();
        setAdminUser("");
      });
  }, []);

  const handleStartNewChat = () => {
    setActiveConversationId(null);
    setActiveConversationTitle("");
    setMessages([]);
    setChatError("");
    setLastFailedQuestion("");
    setView("chat");
  };

  const handleSelectConversation = async (conversationId) => {
    setChatError("");
    setView("chat");
    try {
      const detail = await api.getConversation(conversationId);
      setActiveConversationId(detail.id);
      setActiveConversationTitle(detail.title);
      setMessages(detail.messages || []);
    } catch (err) {
      setChatError(err.message || "Could not load conversation history.");
    }
  };

  const handleDeleteConversation = async (conversationId) => {
    try {
      await api.deleteConversation(conversationId);
      if (conversationId === activeConversationId) {
        handleStartNewChat();
      }
      await refreshSidebarData();
    } catch (err) {
      setChatError(err.message || "Failed to clear conversation.");
    }
  };

  const handleClearCurrentChat = async () => {
    if (activeConversationId) {
      await handleDeleteConversation(activeConversationId);
    } else {
      setMessages([]);
      setChatError("");
    }
  };

  const handleSendMessage = async (questionText) => {
    const trimmed = questionText.trim();
    if (!trimmed) return;

    setView("chat");
    setChatError("");
    setLastFailedQuestion("");

    const optimisticUserMsg = {
      id: `temp-${Date.now()}`,
      role: "user",
      content: trimmed,
      citations: [],
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUserMsg]);
    setIsLoadingChat(true);

    try {
      const response = await api.sendMessage(trimmed, activeConversationId);
      setActiveConversationId(response.conversation_id);
      if (!activeConversationTitle) {
        setActiveConversationTitle(
          trimmed.length > 60 ? `${trimmed.slice(0, 60)}...` : trimmed
        );
      }

      const assistantMsg = {
        id: response.message_id,
        role: "assistant",
        content: response.answer,
        citations: response.citations || [],
        has_contradiction: response.has_contradiction,
        is_not_found: response.is_not_found,
        provider_used: response.provider_used,
        latency_ms: response.latency_ms,
        created_at: response.created_at,
      };
      setMessages((prev) => [...prev, assistantMsg]);
      await refreshSidebarData();
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== optimisticUserMsg.id));
      setLastFailedQuestion(trimmed);
      setChatError(err.message || "Failed to get a response from the assistant.");
    } finally {
      setIsLoadingChat(false);
    }
  };

  const handleOpenAdmin = () => {
    if (adminUser && getStoredToken()) {
      setView("admin");
    } else {
      setLoginModalOpen(true);
    }
  };

  const handleAdminLogout = () => {
    clearAuthSession();
    setAdminUser("");
    setView("chat");
  };

  return (
    <>
      {view === "landing" && (
        <LandingPage
          onStartChat={() => setView("chat")}
          onAskSuggested={(q) => handleSendMessage(q)}
          onOpenAdmin={handleOpenAdmin}
          health={health}
          publicDocuments={publicDocuments}
        />
      )}

      {view === "chat" && (
        <div className="flex h-screen overflow-hidden bg-slate-50">
          <Sidebar
            isOpen={sidebarOpen}
            onClose={() => setSidebarOpen(false)}
            conversations={conversations}
            activeConversationId={activeConversationId}
            onNewChat={handleStartNewChat}
            onSelectConversation={handleSelectConversation}
            onDeleteConversation={handleDeleteConversation}
            documents={publicDocuments}
            onGoHome={() => setView("landing")}
            onOpenAdmin={handleOpenAdmin}
            adminAuth={adminUser}
          />

          <ChatInterface
            messages={messages}
            conversationTitle={activeConversationTitle}
            isLoading={isLoadingChat}
            error={chatError}
            onDismissError={() => setChatError("")}
            onRetryLast={
              lastFailedQuestion ? () => handleSendMessage(lastFailedQuestion) : null
            }
            onSendMessage={handleSendMessage}
            onClearChat={handleClearCurrentChat}
            onOpenSidebar={() => setSidebarOpen(true)}
            onOpenAdmin={handleOpenAdmin}
            health={health}
          />
        </div>
      )}

      {view === "admin" && adminUser && (
        <AdminDashboard
          adminUser={adminUser}
          onLogout={handleAdminLogout}
          onBackToChat={() => {
            refreshSidebarData();
            setView("chat");
          }}
          onOpenConversation={handleSelectConversation}
          onDocumentsChanged={refreshSidebarData}
        />
      )}

      <AdminLoginModal
        isOpen={loginModalOpen}
        onClose={() => setLoginModalOpen(false)}
        onSuccess={(username) => {
          setAdminUser(username);
          setLoginModalOpen(false);
          setView("admin");
        }}
      />
    </>
  );
}
