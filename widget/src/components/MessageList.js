/**
 * MessageList Component
 * 
 * Scrollable container for user and bot messages with timestamps.
 */

export class MessageList extends HTMLElement {
  constructor(options = {}) {
    super();
    this.attachShadow({ mode: 'open' });
    this._messages = options.messages || [];
  }

  connectedCallback() {
    this._render();
    this._renderMessages();
  }

  _render() {
    const style = this._getStyles();
    
    this.shadowRoot.innerHTML = `
      <style>${style}</style>
      <div class="message-list">
        <div class="messages"></div>
        <div class="typing-indicator" style="display: none;">
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
        </div>
      </div>
    `;
  }

  _getStyles() {
    return `
      :host {
        display: block;
        height: 100%;
      }

      .message-list {
        display: flex;
        flex-direction: column;
        gap: 12px;
        height: 100%;
      }

      .messages {
        flex: 1;
        display: flex;
        flex-direction: column;
        gap: 12px;
      }

      .message {
        max-width: 85%;
        padding: 10px 14px;
        border-radius: 16px;
        font-size: 14px;
        line-height: 1.5;
        word-wrap: break-word;
        animation: messageSlideIn 0.3s ease forwards;
        opacity: 0;
        transform: translateY(10px);
      }

      @keyframes messageSlideIn {
        to {
          opacity: 1;
          transform: translateY(0);
        }
      }

      .message.user {
        align-self: flex-end;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-bottom-right-radius: 4px;
      }

      .message.bot {
        align-self: flex-start;
        background: #f5f5f5;
        color: #333;
        border-bottom-left-radius: 4px;
      }

      .message-content {
        white-space: pre-wrap;
      }

      .message-time {
        font-size: 10px;
        opacity: 0.7;
        margin-top: 4px;
      }

      .typing-indicator {
        display: flex;
        align-items: center;
        gap: 4px;
        padding: 12px 16px;
        background: #f5f5f5;
        border-radius: 16px;
        border-bottom-left-radius: 4px;
        width: fit-content;
      }

      .typing-dot {
        width: 8px;
        height: 8px;
        background: #999;
        border-radius: 50%;
        animation: typing 1.4s infinite ease-in-out;
      }

      .typing-dot:nth-child(1) {
        animation-delay: 0s;
      }

      .typing-dot:nth-child(2) {
        animation-delay: 0.2s;
      }

      .typing-dot:nth-child(3) {
        animation-delay: 0.4s;
      }

      @keyframes typing {
        0%, 60%, 100% {
          transform: translateY(0);
          opacity: 0.6;
        }
        30% {
          transform: translateY(-4px);
          opacity: 1;
        }
      }
    `;
  }

  _renderMessages() {
    const container = this.shadowRoot.querySelector('.messages');
    container.innerHTML = '';
    
    this._messages.forEach(msg => {
      this._appendMessage(msg);
    });
    
    this._scrollToBottom();
  }

  _appendMessage(message) {
    const container = this.shadowRoot.querySelector('.messages');
    const time = this._formatTime(message.timestamp);
    
    const messageEl = document.createElement('div');
    messageEl.className = `message ${message.role}`;
    messageEl.dataset.id = message.id;
    
    messageEl.innerHTML = `
      <div class="message-content">${this._escapeHtml(message.content)}</div>
      <div class="message-time">${time}</div>
    `;
    
    container.appendChild(messageEl);
  }

  _formatTime(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }

  _escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  _scrollToBottom() {
    const container = this.shadowRoot.querySelector('.message-list');
    // Trigger reflow for scroll
    setTimeout(() => {
      container.scrollTop = container.scrollHeight;
    }, 0);
  }

  /**
   * Add a new message to the list
   */
  addMessage(message) {
    this._messages.push(message);
    this._appendMessage(message);
    this._scrollToBottom();
  }

  /**
   * Show/hide typing indicator
   */
  showTyping(show) {
    const indicator = this.shadowRoot.querySelector('.typing-indicator');
    if (indicator) {
      indicator.style.display = show ? 'flex' : 'none';
      if (show) {
        this._scrollToBottom();
      }
    }
  }

  /**
   * Clear all messages
   */
  clear() {
    this._messages = [];
    const container = this.shadowRoot.querySelector('.messages');
    container.innerHTML = '';
  }
}

// Register the component
customElements.define('rag-message-list', MessageList);
