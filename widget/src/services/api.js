/**
 * ApiService - API client for RAG Chat Widget
 * 
 * Handles communication with backend APIs for RAG queries,
 * authentication, and subscription status.
 */

export class ApiService {
  constructor(baseUrl, sessionId) {
    this._baseUrl = baseUrl || '/api';
    this._sessionId = sessionId;
  }

  /**
   * Get the default fetch configuration
   */
  _getFetchConfig() {
    return {
      headers: {
        'Content-Type': 'application/json',
        'X-Session-ID': this._sessionId || ''
      }
    };
  }

  /**
   * Fetch widget configuration
   */
  async getWidgetConfig(siteId) {
    try {
      const response = await fetch(
        `${this._baseUrl}/widget/config${siteId ? `?site_id=${encodeURIComponent(siteId)}` : ''}`,
        {
          ...this._getFetchConfig(),
          method: 'GET'
        }
      );
      
      if (!response.ok) {
        throw new Error(`Config fetch failed: ${response.status}`);
      }
      
      return await response.json();
    } catch (error) {
      console.error('[RAG Chat Widget] Failed to fetch config:', error);
      throw error;
    }
  }

  /**
   * Fetch theme configuration
   */
  async getWidgetTheme() {
    try {
      const response = await fetch(
        `${this._baseUrl}/widget/theme`,
        {
          ...this._getFetchConfig(),
          method: 'GET'
        }
      );
      
      if (!response.ok) {
        throw new Error(`Theme fetch failed: ${response.status}`);
      }
      
      return await response.json();
    } catch (error) {
      console.error('[RAG Chat Widget] Failed to fetch theme:', error);
      // Return default theme on error
      return { theme: 'default', colors: {} };
    }
  }

  /**
   * Post a message and get RAG response
   * Note: Uses /query (not /rag/query) as per main.py
   */
  async postMessage(question) {
    try {
      const response = await fetch(
        `${this._baseUrl}/query`,
        {
          ...this._getFetchConfig(),
          method: 'POST',
          body: JSON.stringify({ question })
        }
      );
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Query failed: ${response.status}`);
      }
      
      return await response.json();
    } catch (error) {
      console.error('[RAG Chat Widget] RAG query failed:', error);
      throw error;
    }
  }

  /**
   * Get subscription status
   */
  async getSubscriptionStatus() {
    try {
      const response = await fetch(
        `${this._baseUrl}/payments/subscription`,
        {
          ...this._getFetchConfig(),
          method: 'GET'
        }
      );
      
      if (!response.ok) {
        throw new Error(`Subscription fetch failed: ${response.status}`);
      }
      
      return await response.json();
    } catch (error) {
      console.error('[RAG Chat Widget] Failed to fetch subscription:', error);
      // Return default free tier on error
      return { tier: 'free', features: [] };
    }
  }

  /**
   * Authenticate user (for premium features)
   */
  async authenticate(token) {
    try {
      const response = await fetch(
        `${this._baseUrl}/auth/verify`,
        {
          ...this._getFetchConfig(),
          method: 'POST',
          headers: {
            ...this._getFetchConfig().headers,
            'Authorization': `Bearer ${token}`
          }
        }
      );
      
      if (!response.ok) {
        throw new Error(`Auth failed: ${response.status}`);
      }
      
      return await response.json();
    } catch (error) {
      console.error('[RAG Chat Widget] Authentication failed:', error);
      throw error;
    }
  }

  /**
   * Report widget event for analytics
   */
  async reportEvent(eventType, metadata = {}) {
    try {
      await fetch(
        `${this._baseUrl}/widget/analytics`,
        {
          ...this._getFetchConfig(),
          method: 'POST',
          body: JSON.stringify({
            event: eventType,
            metadata,
            sessionId: this._sessionId
          })
        }
      );
    } catch (error) {
      // Silently fail - analytics are not critical
      console.warn('[RAG Chat Widget] Analytics report failed:', error);
    }
  }

  /**
   * Report analytics event to backend (alias for reportEvent)
   */
  async reportAnalytics(data) {
    return this.reportEvent(data.event, data.metadata);
  }
}
