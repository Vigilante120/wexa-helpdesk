const axios = require('axios');
const { logger } = require('../database');

const AGENT_WORKER_URL = process.env.AGENT_WORKER_URL || 'http://localhost:8000';

class AgentService {
  async triggerTriage(ticketId, traceId) {
    try {
      logger.info(`Triggering triage for ticket: ${ticketId} with trace: ${traceId}`);

      const response = await axios.post(`${AGENT_WORKER_URL}/api/agent/triage`, {
        ticketId,
        traceId
      }, {
        timeout: 30000,
        headers: {
          'Content-Type': 'application/json'
        }
      });

      logger.info(`Triage completed for ticket: ${ticketId}`, response.data);
      return response.data;

    } catch (error) {
      logger.error(`Triage failed for ticket: ${ticketId}`, {
        error: error.message,
        status: error.response?.status,
        data: error.response?.data
      });
      throw error;
    }
  }

  async getHealthStatus() {
    try {
      const response = await axios.get(`${AGENT_WORKER_URL}/health`, {
        timeout: 5000
      });
      return response.data;
    } catch (error) {
      logger.error('Agent worker health check failed:', error.message);
      return { status: 'unhealthy', error: error.message };
    }
  }
}

module.exports = new AgentService();
