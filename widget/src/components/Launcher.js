/**
 * Launcher Component
 * 
 * Floating button that toggles the chat window open/closed.
 */

export class Launcher extends HTMLElement {
  constructor(options = {}) {
    super();
    this.attachShadow({ mode: 'open' });
    this._onClick = options.onClick || (() => {});
    this._isOpen = false;
  }

  connectedCallback() {
    this._render();
    this._attachEventListeners();
  }

  _render() {
    const style = this._getStyles();
    const icon = this._getIcon();
    
    this.shadowRoot.innerHTML = `
      <style>${style}</style>
      <button class="launcher" aria-label="Open chat">
        ${icon}
      </button>
    `;
  }

  _getStyles() {
    return `
      :host {
        display: inline-block;
      }

      .launcher {
        width: 60px;
        height: 60px;
        border-radius: 50%;
        border: none;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        cursor: pointer;
        box-shadow: 0 4px 16px rgba(102, 126, 234, 0.4);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        display: flex;
        align-items: center;
        justify-content: center;
      }

      .launcher:hover {
        transform: scale(1.05);
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.5);
      }

      .launcher:active {
        transform: scale(0.95);
      }

      .launcher svg {
        width: 28px;
        height: 28px;
        transition: transform 0.3s ease;
      }

      .launcher.open svg {
        transform: rotate(90deg);
      }

      .launcher .close-icon {
        display: none;
      }

      .launcher.open .chat-icon {
        display: none;
      }

      .launcher.open .close-icon {
        display: block;
      }
    `;
  }

  _getIcon() {
    return `
      <svg class="chat-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
      </svg>
      <svg class="close-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <line x1="18" y1="6" x2="6" y2="18"></line>
        <line x1="6" y1="6" x2="18" y2="18"></line>
      </svg>
    `;
  }

  _attachEventListeners() {
    const button = this.shadowRoot.querySelector('.launcher');
    button.addEventListener('click', this._onClick);
  }

  setOpen(isOpen) {
    this._isOpen = isOpen;
    const button = this.shadowRoot.querySelector('.launcher');
    if (button) {
      if (isOpen) {
        button.classList.add('open');
        button.setAttribute('aria-label', 'Close chat');
      } else {
        button.classList.remove('open');
        button.setAttribute('aria-label', 'Open chat');
      }
    }
  }
}

// Register the component
customElements.define('rag-launcher', Launcher);
