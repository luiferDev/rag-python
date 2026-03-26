/**
 * ChatWindow Component
 * 
 * The expandable panel containing header, message list, and input area.
 */

export class ChatWindow extends HTMLElement {
  constructor(options = {}) {
    super();
    this.attachShadow({ mode: 'open' });
    this._title = options.title || 'Chat';
    this._onClose = options.onClose || (() => {});
  }

  connectedCallback() {
    this._render();
  }

  _render() {
    const style = this._getStyles();
    
    this.shadowRoot.innerHTML = `
      <style>${style}</style>
      <div class="chat-window">
        <div class="header">
          <div class="header-content">
            <div class="avatar">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
              </svg>
            </div>
            <div class="title-area">
              <span class="title">${this._title}</span>
              <span class="status">Online</span>
            </div>
          </div>
          <button class="close-btn" aria-label="Close chat">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <line x1="18" y1="6" x2="6" y2="18"></line>
              <line x1="6" y1="6" x2="18" y2="18"></line>
            </svg>
          </button>
        </div>
        <div class="body">
          <div class="messages-container"></div>
          <div class="input-container"></div>
        </div>
      </div>
    `;

    this._attachEventListeners();
  }

  _getStyles() {
    return `
      :host {
        display: block;
      }

      .chat-window {
        width: 380px;
        max-width: calc(100vw - 40px);
        height: 520px;
        max-height: calc(100vh - 100px);
        background: #fff;
        border-radius: 16px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.12);
        display: flex;
        flex-direction: column;
        overflow: hidden;
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      }

      .header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 16px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
      }

      .header-content {
        display: flex;
        align-items: center;
        gap: 12px;
      }

      .avatar {
        width: 40px;
        height: 40px;
        background: rgba(255, 255, 255, 0.2);
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
      }

      .avatar svg {
        width: 22px;
        height: 22px;
      }

      .title-area {
        display: flex;
        flex-direction: column;
      }

      .title {
        font-size: 16px;
        font-weight: 600;
      }

      .status {
        font-size: 12px;
        opacity: 0.9;
        display: flex;
        align-items: center;
        gap: 4px;
      }

      .status::before {
        content: '';
        width: 8px;
        height: 8px;
        background: #4ade80;
        border-radius: 50%;
      }

      .close-btn {
        width: 32px;
        height: 32px;
        border: none;
        background: rgba(255, 255, 255, 0.15);
        border-radius: 8px;
        color: white;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: background 0.2s ease;
      }

      .close-btn:hover {
        background: rgba(255, 255, 255, 0.25);
      }

      .close-btn svg {
        width: 18px;
        height: 18px;
      }

      .body {
        flex: 1;
        display: flex;
        flex-direction: column;
        overflow: hidden;
      }

      .messages-container {
        flex: 1;
        overflow-y: auto;
        padding: 16px;
        display: flex;
        flex-direction: column;
        gap: 12px;
      }

      .input-container {
        border-top: 1px solid #eee;
        padding: 12px;
      }

      /* Scrollbar styling */
      .messages-container::-webkit-scrollbar {
        width: 6px;
      }

      .messages-container::-webkit-scrollbar-track {
        background: transparent;
      }

      .messages-container::-webkit-scrollbar-thumb {
        background: #ddd;
        border-radius: 3px;
      }

      .messages-container::-webkit-scrollbar-thumb:hover {
        background: #ccc;
      }
    `;
  }

  _attachEventListeners() {
    const closeBtn = this.shadowRoot.querySelector('.close-btn');
    closeBtn.addEventListener('click', this._onClose);
  }

  /**
   * Get the body container for adding MessageList and InputArea
   */
  getBody() {
    return this.shadowRoot.querySelector('.body');
  }

  /**
   * Get the messages container
   */
  getMessagesContainer() {
    return this.shadowRoot.querySelector('.messages-container');
  }

  /**
   * Get the input container
   */
  getInputContainer() {
    return this.shadowRoot.querySelector('.input-container');
  }
}

// Register the component
customElements.define('rag-chat-window', ChatWindow);
