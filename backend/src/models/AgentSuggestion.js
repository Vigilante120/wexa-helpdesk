const mongoose = require('mongoose');

const agentSuggestionSchema = new mongoose.Schema({
  ticketId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Ticket',
    required: true
  },
  traceId: {
    type: String,
    required: true
  },
  predictedCategory: {
    type: String,
    enum: ['billing', 'tech', 'shipping', 'other'],
    required: true
  },
  articleIds: {
    type: [mongoose.Schema.Types.ObjectId],
    ref: 'Article',
    default: []
  },
  draftReply: {
    type: String,
    required: true,
    maxlength: 2000
  },
  confidence: {
    type: Number,
    required: true,
    min: 0,
    max: 1
  },
  autoClosed: {
    type: Boolean,
    default: false
  },
  modelInfo: {
    provider: { type: String, default: 'stub' },
    model: { type: String, default: 'deterministic' },
    promptVersion: { type: String, default: '1.0' },
    latencyMs: { type: Number, default: 0 }
  },
  reasoning: {
    classificationReason: String,
    retrievalScore: Number,
    confidenceFactors: [String]
  },
  createdAt: {
    type: Date,
    default: Date.now
  }
});

module.exports = mongoose.model('AgentSuggestion', agentSuggestionSchema);
