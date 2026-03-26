/**
 * InputArea Component
 * 
 * Text input with send button and typing indicator placeholder.
 */

export class InputArea extends HTMLElement {
  constructor(options = {}) {
    super();
    this.attachShadow({ mode: 'open' });
    this._onSend = options.onSend || ((text) => {});
  }

  connectedCallback() {
    this._render();
    this._attachEventListeners();
  }

  _render() {
    const style = this._getStyles();
    
    this.shadowRoot.innerHTML = `
      <style>${style}</style>
      <div class="input-area">
        <input 
          type="text" 
          class="message-input" 
          placeholder="Type a message..."
          aria-label="Type a message"
        />
        <button class="send-btn" aria-label="Send message" disabled>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="22" y1="2" x2="11" y2="13"></line>
            <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
          </svg>
        </button>
      </div>
    `;
  }

  _getStyles() {
    return `
      :host {
        display: block;
      }

      .input-area {
        display: flex;
        align-items: center;
        gap: 8px;
      }

      .message-input {
        flex: 1;
        padding: 12px 16px;
        border: 1px solid #e0e0e0;
        border-radius: 24px;
        font-size: 14px;
        font-family: inherit;
        outline: none;
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
      }

      .message-input:focus {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
      }

      .message-input::placeholder {
        color: #999;
      }

      .send-btn {
        width: 44px;
        height: 44px;
        border: none;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 50%;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: transform 0.2s ease, opacity 0.2s ease;
        flex-shrink: 0;
      }

      .send-btn:hover:not(:disabled) {
        transform: scale(1.05);
      }

      .send-btn:active:not(:disabled) {
        transform: scale(0.95);
      }

      .send-btn:disabled {
        opacity: 0.5;
        cursor: not-allowed;
      }

      .send-btn svg {
        width: 20px;
        height: 20px;
      }
    `;
  }

  _attachEventListeners() {
    const input = this.shadowRoot.querySelector('.message-input');
    const sendBtn = this.shadowRoot.querySelector('.send-btn');

    // Handle input changes
    input.addEventListener('input', () => {
      const hasText = input.value.trim().length > 0;
      sendBtn.disabled = !hasText;
    });

    // Handle send on button click
    sendBtn.addEventListener('click', () => {
      this._send();
    });

    // Handle send on Enter key
    input.addEventListener('keypress', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        this._send();
      }
    });

    // Store references
    this._input = input;
    this._sendBtn = sendBtn;
  }

  _send() {
    const text = this._input.value.trim();
    if (text) {
      this._onSend(text);
      this._input.value = '';
      this._sendBtn.disabled = true;
      this._input.focus();
    }
  }

  /**
   * Focus the input
   */
  focus() {
    if (this._input) {
      this._input.focus();
    }
  }

  /**
   * Set placeholder text
   */
  setPlaceholder(text) {
    if (this._input) {
      this._input.placeholder = text;
    }
  }
}

// Register the component
customElements.define('rag-input-area', InputArea);
