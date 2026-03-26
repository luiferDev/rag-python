/**
 * RagChatWidget - Main Web Component
 * 
 * An embeddable chat widget for RAG-powered AI conversations.
 * Uses Shadow DOM for scoped styling.
 */
import { Launcher } from './components/Launcher.js';
import { ChatWindow } from './components/ChatWindow.js';
import { MessageList } from './components/MessageList.js';
import { InputArea } from './components/InputArea.js';
import { ApiService } from './services/api.js';

const STORAGE_KEYS = {
  SESSION: 'rag_widget_session',
  MESSAGES: 'rag_widget_messages'
};

const DEFAULT_CONFIG = {
  apiBaseUrl: '/api',
  welcomeMessage: 'Hi! How can I help you today?',
  siteName: 'RAG Assistant',
  theme: {
    primaryColor: '#667eea',
    secondaryColor: '#764ba2'
  }
};

export class RagChatWidget extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._isOpen = false;
    this._isLoading = true;
    this._config = { ...DEFAULT_CONFIG };
    this._sessionId = null;
    this._messages = [];
    this._apiService = null;
  }

  connectedCallback() {
    this._loadSession();
    this._loadMessages();
    this._initApiService();
    this._loadConfigAndTheme();
    this._render();
    this._attachEventListeners();
  }

  /**
   * Load config and theme in parallel
   */
  async _loadConfigAndTheme() {
    this._isLoading = true;
    this._updateLoadingState();
    
    try {
      // Load config and theme in parallel
      const [config, themeData] = await Promise.all([
        this._apiService.getWidgetConfig(),
        this._apiService.getWidgetTheme()
      ]);
      
      // Apply config
      if (config) {
        this._config = {
          ...this._config,
          siteName: config.site_name || this._config.siteName,
          welcomeMessage: config.welcome_message || this._config.welcomeMessage,
          apiBaseUrl: config.api_base_url || this._config.apiBaseUrl,
          ...(config.theme && { theme: config.theme })
        };
      }
      
      // Apply theme
      if (themeData && themeData.colors) {
        this._config.theme = {
          ...this._config.theme,
          primaryColor: themeData.colors.primary || this._config.theme.primaryColor,
          secondaryColor: themeData.colors.secondary || this._config.theme.secondaryColor
        };
        
        if (themeData.is_premium) {
          this.classList.add('premium');
        }
      }
      
    } catch (error) {
      console.warn('[RAG Chat Widget] Config/Theme load error:', error);
    } finally {
      this._isLoading = false;
      this._updateLoadingState();
    }
  }

  /**
   * Update loading state in UI
   */
  _updateLoadingState() {
    if (!this.shadowRoot) return;
    
    const skeleton = this.shadowRoot.querySelector('.loading-skeleton');
    if (skeleton) {
      skeleton.style.display = this._isLoading ? 'flex' : 'none';
    }
    
    // Update launcher visibility
    const launcherContainer = this.shadowRoot.querySelector('.launcher-container');
    if (launcherContainer) {
      launcherContainer.style.opacity = this._isLoading ? '0.5' : '1';
      launcherContainer.style.pointerEvents = this._isLoading ? 'none' : 'auto';
    }
  }

  /**
   * Legacy method for backward compatibility
   */
  async _loadConfig() {
    await this._loadConfigAndTheme();
  }

  /**
   * Load or create session ID from localStorage
   */
  _loadSession() {
    let session = localStorage.getItem(STORAGE_KEYS.SESSION);
    if (!session) {
      session = this._generateUUID();
      localStorage.setItem(STORAGE_KEYS.SESSION, session);
    }
    this._sessionId = session;
  }

  /**
   * Load message history from localStorage
   */
  _loadMessages() {
    const stored = localStorage.getItem(STORAGE_KEYS.MESSAGES);
    if (stored) {
      try {
        this._messages = JSON.parse(stored);
      } catch (e) {
        console.warn('[RAG Chat Widget] Failed to parse stored messages:', e);
        this._messages = [];
      }
    }
  }

  /**
   * Save messages to localStorage
   */
  _saveMessages() {
    localStorage.setItem(STORAGE_KEYS.MESSAGES, JSON.stringify(this._messages));
  }

  /**
   * Initialize API service
   */
  _initApiService() {
    this._apiService = new ApiService(this._config.apiBaseUrl, this._sessionId);
  }

  /**
   * Generate UUID for session
   */
  _generateUUID() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
      const r = Math.random() * 16 | 0;
      const v = c === 'x' ? r : (r & 0x3 | 0x8);
      return v.toString(16);
    });
  }

  /**
   * Render the widget structure
   */
  _render() {
    const style = this._getStyles();
    const html = `
      <div class="widget-container">
        <div class="loading-skeleton">
          <div class="skeleton-pulse"></div>
        </div>
        <div class="launcher-container"></div>
        <div class="chat-window-container"></div>
      </div>
    `;
    
    this.shadowRoot.innerHTML = `<style>${style}</style>${html}`;
    
    // Mount components
    this._mountComponents();
  }

  /**
   * Get CSS styles
   */
  _getStyles() {
    return `
      :host {
        --primary-color: ${this._config.theme.primaryColor};
        --secondary-color: ${this._config.theme.secondaryColor};
        --text-color: #333;
        --bg-color: #fff;
        --border-radius: 12px;
        --shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
        --transition-speed: 0.3s;
        
        position: fixed;
        bottom: 20px;
        right: 20px;
        z-index: 999999;
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      }

      .widget-container {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
      }

      /* Loading Skeleton */
      .loading-skeleton {
        display: none;
        align-items: center;
        justify-content: center;
        width: 60px;
        height: 60px;
        margin-bottom: 16px;
      }

      .skeleton-pulse {
        width: 40px;
        height: 40px;
        border-radius: 50%;
        background: linear-gradient(135deg, var(--primary-color), var(--secondary-color));
        animation: pulse 1.5s ease-in-out infinite;
      }

      @keyframes pulse {
        0%, 100% {
          transform: scale(1);
          opacity: 1;
        }
        50% {
          transform: scale(1.1);
          opacity: 0.7;
        }
      }

      .chat-window-container {
        margin-bottom: 16px;
        opacity: 0;
        transform: translateY(20px);
        pointer-events: none;
        transition: opacity var(--transition-speed) ease, 
                    transform var(--transition-speed) ease;
      }

      .chat-window-container.open {
        opacity: 1;
        transform: translateY(0);
        pointer-events: auto;
      }

      .launcher-container {
        transition: transform 0.2s ease;
      }

      .launcher-container:hover {
        transform: scale(1.05);
      }
    `;
  }

  /**
   * Mount child components
   */
  _mountComponents() {
    const launcherContainer = this.shadowRoot.querySelector('.launcher-container');
    const chatWindowContainer = this.shadowRoot.querySelector('.chat-window-container');

    // Create Launcher
    const launcher = new Launcher({
      onClick: () => this.toggleChat()
    });
    launcherContainer.appendChild(launcher);

    // Create ChatWindow
    const chatWindow = new ChatWindow({
      title: this._config.siteName,
      onClose: () => this.toggleChat()
    });
    chatWindowContainer.appendChild(chatWindow);

    // Store references
    this._launcher = launcher;
    this._chatWindow = chatWindow;

    // Add MessageList and InputArea to ChatWindow
    if (chatWindow.getBody) {
      const body = chatWindow.getBody();
      
      const messageList = new MessageList({
        messages: this._messages
      });
      body.appendChild(messageList);
      this._messageList = messageList;

      const inputArea = new InputArea({
        onSend: (text) => this._handleSendMessage(text)
      });
      body.appendChild(inputArea);
      this._inputArea = inputArea;
    }
  }

  /**
   * Attach event listeners
   */
  _attachEventListeners() {
    // Handle window messages for configuration
    window.addEventListener('message', (event) => {
      if (event.data?.type === 'rag-widget-config') {
        this._updateConfig(event.data.config);
      }
    });
  }

  /**
   * Toggle chat window open/closed
   */
  toggleChat() {
    this._isOpen = !this._isOpen;
    
    const chatWindowContainer = this.shadowRoot.querySelector('.chat-window-container');
    
    if (this._isOpen) {
      chatWindowContainer.classList.add('open');
      this._launcher.setOpen(true);
      
      // Show welcome message if no messages
      if (this._messages.length === 0) {
        this._addBotMessage(this._config.welcomeMessage);
      }
      
      // Report session start
      this._reportAnalytics('chat_opened');
      
      // Focus input
      setTimeout(() => {
        if (this._inputArea?.focus) {
          this._inputArea.focus();
        }
      }, 300);
    } else {
      chatWindowContainer.classList.remove('open');
      this._launcher.setOpen(false);
      
      // Report session end
      this._reportAnalytics('chat_closed');
    }
  }

  /**
   * Handle sending a message
   */
  async _handleSendMessage(text) {
    if (!text.trim()) return;

    // Add user message
    this._addUserMessage(text);
    
    // Show typing indicator
    this._messageList?.showTyping(true);

    try {
      // Call RAG API
      const response = await this._apiService.postMessage(text);
      
      // Hide typing indicator
      this._messageList?.showTyping(false);

      // Add bot response
      if (response.answer) {
        this._addBotMessage(response.answer);
      } else if (response.error) {
        this._addBotMessage('Sorry, I encountered an error. Please try again.');
      }
    } catch (error) {
      console.error('[RAG Chat Widget] API error:', error);
      this._messageList?.showTyping(false);
      this._addBotMessage('Sorry, I\'m having trouble connecting. Please try again later.');
    }
  }

  /**
   * Add user message to the list
   */
  _addUserMessage(text) {
    const message = {
      id: this._generateUUID(),
      role: 'user',
      content: text,
      timestamp: new Date().toISOString()
    };
    
    this._messages.push(message);
    this._saveMessages();
    this._messageList?.addMessage(message);
    
    // Report analytics event
    this._reportAnalytics('message_sent', { role: 'user', charCount: text.length });
  }

  /**
   * Add bot message to the list
   */
  _addBotMessage(text) {
    const message = {
      id: this._generateUUID(),
      role: 'bot',
      content: text,
      timestamp: new Date().toISOString()
    };
    
    this._messages.push(message);
    this._saveMessages();
    this._messageList?.addMessage(message);
    
    // Report analytics event
    this._reportAnalytics('message_received', { role: 'bot' });
  }

  /**
   * Report analytics event to backend
   */
  async _reportAnalytics(event, metadata = {}) {
    try {
      await this._apiService.reportAnalytics({
        event,
        metadata,
        session_id: this._sessionId
      });
    } catch (error) {
      // Silently fail - analytics are not critical
    }
  }

  /**
   * Update widget configuration
   */
  _updateConfig(config) {
    this._config = { ...this._config, ...config };
    
    // Re-render with new config
    this._render();
    this._attachEventListeners();
  }

  /**
   * Set custom theme colors
   */
  setTheme(theme) {
    this._config.theme = { ...this._config.theme, ...theme };
    
    // Update CSS variables
    const host = this.shadowRoot.host;
    if (host) {
      host.style.setProperty('--primary-color', this._config.theme.primaryColor);
      host.style.setProperty('--secondary-color', this._config.theme.secondaryColor);
    }
  }
}
