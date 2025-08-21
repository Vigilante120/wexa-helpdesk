const express = require('express');
const router = express.Router();
const Ticket = require('../models/Ticket');
const AuditLog = require('../models/AuditLog');
const { auth } = require('../middleware/auth');
const fetch = require('node-fetch');

// AI trigger function
const triggerAI = async (ticketId) => {
  try {
    const response = await fetch('http://agent-worker:8000/api/agent/triage', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        ticket_id: ticketId.toString(),
        trace_id: `auto-${Date.now()}`
      })
    });
    
    if (response.ok) {
      console.log('✅ AI processing triggered for ticket:', ticketId);
    } else {
      const errorText = await response.text();
      console.log('❌ AI trigger failed:', response.status, errorText);
    }
  } catch (error) {
    console.log('❌ AI trigger error:', error.message);
  }
};

// Helper function to transform ticket data
const transformTicket = (ticket) => {
  const ticketObj = ticket.toObject ? ticket.toObject() : ticket;
  return {
    ...ticketObj,
    id: ticketObj._id.toString(), // Map _id to id
    repliesCount: ticketObj.replies ? ticketObj.replies.length : 0
  };
};

// Get all tickets
router.get('/', auth, async (req, res) => {
  try {
    const {
      status,
      category,
      priority,
      assignee,
      createdBy,
      limit = 50,
      skip = 0,
      sortBy = 'createdAt',
      sortOrder = 'desc'
    } = req.query;

    // Build filter object
    const filter = {};
    
    // Role-based filtering
    if (req.user.role === 'user') {
      filter.createdBy = req.user.id;
    }
    
    if (status) filter.status = status;
    if (category) filter.category = category;
    if (priority) filter.priority = priority;
    if (assignee) filter.assignee = assignee;
    if (createdBy && req.user.role !== 'user') filter.createdBy = createdBy;

    // Build sort object
    const sort = {};
    sort[sortBy] = sortOrder === 'desc' ? -1 : 1;

    const tickets = await Ticket.find(filter)
      .populate('createdBy', 'name email')
      .populate('assignee', 'name email')
      .sort(sort)
      .limit(parseInt(limit))
      .skip(parseInt(skip));

    // Transform tickets with proper ID mapping
    const ticketsWithCounts = tickets.map(transformTicket);

    res.json({
      success: true,
      tickets: ticketsWithCounts,
      total: await Ticket.countDocuments(filter)
    });

  } catch (error) {
    console.error('Error fetching tickets:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to fetch tickets'
    });
  }
});

// Create new ticket
router.post('/', auth, async (req, res) => {
  try {
    const { title, description, category, priority, attachmentUrls } = req.body;

    // Validation
    if (!title || !description) {
      return res.status(400).json({
        success: false,
        message: 'Title and description are required'
      });
    }

    const ticket = new Ticket({
      title: title.trim(),
      description: description.trim(),
      category: category || 'other',
      priority: priority || 'medium',
      createdBy: req.user.id,
      status: 'open',
      attachmentUrls: attachmentUrls || [],
      createdAt: new Date(),
      updatedAt: new Date()
    });

    const savedTicket = await ticket.save();

    // Populate the createdBy field for response
    await savedTicket.populate('createdBy', 'name email');

    // Create audit log
    try {
      const auditLog = new AuditLog({
        ticketId: savedTicket._id,
        traceId: `create-${Date.now()}`,
        actor: 'user',
        actorId: req.user.id,
        action: 'TICKET_CREATED',
        meta: {
          category: savedTicket.category,
          priority: savedTicket.priority,
          title: savedTicket.title
        },
        timestamp: new Date()
      });
      
      await auditLog.save();
    } catch (auditError) {
      console.error('Failed to create audit log:', auditError);
    }

    // 🚀 Trigger AI processing
    setImmediate(() => {
      triggerAI(savedTicket._id);
    });

    res.status(201).json({
      success: true,
      ticket: transformTicket(savedTicket),
      message: 'Ticket created successfully! AI is processing it now...'
    });

  } catch (error) {
    console.error('Error creating ticket:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to create ticket'
    });
  }
});

// Get ticket by ID
router.get('/:id', auth, async (req, res) => {
  try {
    const ticketId = req.params.id;

    // Validate ObjectId
    if (!ticketId || ticketId === 'undefined' || ticketId === 'null') {
      return res.status(404).json({
        success: false,
        message: 'Invalid ticket ID'
      });
    }

    const ticket = await Ticket.findById(ticketId)
      .populate('createdBy', 'name email role')
      .populate('assignee', 'name email role');

    if (!ticket) {
      return res.status(404).json({
        success: false,
        message: 'Ticket not found'
      });
    }

    // Check permissions
    if (req.user.role === 'user' && ticket.createdBy._id.toString() !== req.user.id) {
      return res.status(403).json({
        success: false,
        message: 'Access denied'
      });
    }

    res.json({
      success: true,
      ticket: transformTicket(ticket)
    });

  } catch (error) {
    console.error('Error fetching ticket:', error);
    
    // Check if it's a valid ObjectId
    if (error.name === 'CastError') {
      return res.status(404).json({
        success: false,
        message: 'Invalid ticket ID format'
      });
    }
    
    res.status(500).json({
      success: false,
      message: 'Failed to fetch ticket'
    });
  }
});

// Update ticket
router.put('/:id', auth, async (req, res) => {
  try {
    const { status, priority, assignee, category } = req.body;
    
    const ticket = await Ticket.findById(req.params.id);
    
    if (!ticket) {
      return res.status(404).json({
        success: false,
        message: 'Ticket not found'
      });
    }

    // Permission check
    const canUpdate = req.user.role === 'admin' || 
                     req.user.role === 'agent' || 
                     (req.user.role === 'user' && ticket.createdBy.toString() === req.user.id);
    
    if (!canUpdate) {
      return res.status(403).json({
        success: false,
        message: 'Access denied'
      });
    }

    // Update fields
    const updates = {};
    if (status && req.user.role !== 'user') updates.status = status;
    if (priority && req.user.role !== 'user') updates.priority = priority;
    if (assignee && req.user.role === 'admin') updates.assignee = assignee;
    if (category && req.user.role !== 'user') updates.category = category;
    
    updates.updatedAt = new Date();

    // Special status updates
    if (status === 'resolved') {
      updates.resolvedAt = new Date();
      updates.resolvedBy = req.user.id;
    }

    if (status === 'closed') {
      updates.closedAt = new Date();
      updates.closedBy = req.user.id;
    }

    const updatedTicket = await Ticket.findByIdAndUpdate(
      req.params.id,
      updates,
      { new: true }
    ).populate('createdBy assignee', 'name email');

    // Create audit log
    try {
      const auditLog = new AuditLog({
        ticketId: updatedTicket._id,
        traceId: `update-${Date.now()}`,
        actor: req.user.role,
        actorId: req.user.id,
        action: 'STATUS_CHANGED',
        meta: {
          oldStatus: ticket.status,
          newStatus: updates.status,
          changes: Object.keys(updates)
        },
        timestamp: new Date()
      });
      
      await auditLog.save();
    } catch (auditError) {
      console.error('Failed to create audit log:', auditError);
    }

    res.json({
      success: true,
      ticket: transformTicket(updatedTicket)
    });

  } catch (error) {
    console.error('Error updating ticket:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to update ticket'
    });
  }
});

// Add reply to ticket
router.post('/:id/replies', auth, async (req, res) => {
  try {
    const { content, isInternal } = req.body;
    
    if (!content || content.trim().length === 0) {
      return res.status(400).json({
        success: false,
        message: 'Reply content is required'
      });
    }

    const ticket = await Ticket.findById(req.params.id);
    
    if (!ticket) {
      return res.status(404).json({
        success: false,
        message: 'Ticket not found'
      });
    }

    const reply = {
      content: content.trim(),
      author: req.user.id,
      authorType: req.user.role,
      timestamp: new Date(),
      isInternal: isInternal || false
    };

    ticket.replies = ticket.replies || [];
    ticket.replies.push(reply);
    ticket.updatedAt = new Date();

    // If customer replies, reopen ticket
    if (req.user.role === 'user' && ['resolved', 'closed'].includes(ticket.status)) {
      ticket.status = 'waiting_human';
    }

    await ticket.save();

    // Populate the reply author
    await ticket.populate('replies.author', 'name email');

    // Create audit log
    try {
      const auditLog = new AuditLog({
        ticketId: ticket._id,
        traceId: `reply-${Date.now()}`,
        actor: req.user.role,
        actorId: req.user.id,
        action: 'REPLY_SENT',
        meta: {
          replyLength: content.length,
          isInternal: isInternal || false,
          authorType: req.user.role
        },
        timestamp: new Date()
      });
      
      await auditLog.save();
    } catch (auditError) {
      console.error('Failed to create audit log:', auditError);
    }

    res.json({
      success: true,
      ticket: transformTicket(ticket),
      message: 'Reply added successfully'
    });

  } catch (error) {
    console.error('Error adding reply:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to add reply'
    });
  }
});

// Get audit logs for ticket
router.get('/:id/audit', auth, async (req, res) => {
  try {
    const ticket = await Ticket.findById(req.params.id);
    
    if (!ticket) {
      return res.status(404).json({
        success: false,
        message: 'Ticket not found'
      });
    }

    // Permission check
    if (req.user.role === 'user' && ticket.createdBy.toString() !== req.user.id) {
      return res.status(403).json({
        success: false,
        message: 'Access denied'
      });
    }

    const auditLogs = await AuditLog.find({ ticketId: req.params.id })
      .sort({ timestamp: -1 })
      .limit(100);

    res.json({
      success: true,
      auditLogs
    });

  } catch (error) {
    console.error('Error fetching audit logs:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to fetch audit logs'
    });
  }
});

// Delete ticket (admin only)
router.delete('/:id', auth, async (req, res) => {
  try {
    if (req.user.role !== 'admin') {
      return res.status(403).json({
        success: false,
        message: 'Access denied. Admin role required.'
      });
    }

    const ticket = await Ticket.findById(req.params.id);
    
    if (!ticket) {
      return res.status(404).json({
        success: false,
        message: 'Ticket not found'
      });
    }

    // Delete related audit logs
    await AuditLog.deleteMany({ ticketId: req.params.id });
    
    // Delete the ticket
    await Ticket.findByIdAndDelete(req.params.id);

    res.json({
      success: true,
      message: 'Ticket deleted successfully'
    });

  } catch (error) {
    console.error('Error deleting ticket:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to delete ticket'
    });
  }
});

// Get ticket statistics
router.get('/stats/summary', auth, async (req, res) => {
  try {
    const filter = {};
    
    // Role-based filtering
    if (req.user.role === 'user') {
      filter.createdBy = req.user.id;
    }

    const stats = await Ticket.aggregate([
      { $match: filter },
      {
        $group: {
          _id: '$status',
          count: { $sum: 1 }
        }
      }
    ]);

    const summary = {
      total: 0,
      open: 0,
      triaged: 0,
      waiting_human: 0,
      resolved: 0,
      closed: 0
    };

    stats.forEach(stat => {
      summary[stat._id] = stat.count;
      summary.total += stat.count;
    });

    // Combine resolved and closed
    summary.resolved = summary.resolved + summary.closed;

    res.json({
      success: true,
      stats: summary
    });

  } catch (error) {
    console.error('Error fetching ticket stats:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to fetch ticket statistics'
    });
  }
});

module.exports = router;
