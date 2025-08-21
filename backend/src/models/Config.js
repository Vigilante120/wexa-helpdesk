const mongoose = require('mongoose');

const configSchema = new mongoose.Schema({
  autoCloseEnabled: {
    type: Boolean,
    default: true
  },
  confidenceThreshold: {
    type: Number,
    default: 0.78,
    min: 0,
    max: 1
  },
  slaHours: {
    type: Number,
    default: 24,
    min: 1
  },
  categoryThresholds: {
    billing: { type: Number, default: 0.75, min: 0, max: 1 },
    tech: { type: Number, default: 0.80, min: 0, max: 1 },
    shipping: { type: Number, default: 0.70, min: 0, max: 1 },
    other: { type: Number, default: 0.85, min: 0, max: 1 }
  },
  agentSettings: {
    maxRetries: { type: Number, default: 3 },
    timeoutMs: { type: Number, default: 30000 },
    enableRealTimeUpdates: { type: Boolean, default: true }
  },
  updatedAt: {
    type: Date,
    default: Date.now
  },
  updatedBy: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User'
  }
});

// Ensure only one config document exists
configSchema.index({ _id: 1 }, { unique: true });

configSchema.pre('save', function(next) {
  this.updatedAt = new Date();
  next();
});

module.exports = mongoose.model('Config', configSchema);
