// Main entry point for the RAG Chat Widget
import { RagChatWidget } from './RagChatWidget.js';

// Auto-initialize when script loads
function initWidget() {
  // Check if already defined
  if (!customElements.get('rag-chat-widget')) {
    customElements.define('rag-chat-widget', RagChatWidget);
  }
  
  // Create widget instance
  const widget = document.createElement('rag-chat-widget');
  document.body.appendChild(widget);
  
  console.log('[RAG Chat Widget] Initialized');
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initWidget);
} else {
  initWidget();
}

// Export for manual initialization
export { RagChatWidget };
