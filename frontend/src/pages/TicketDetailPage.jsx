import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import toast from 'react-hot-toast';

export default function TicketDetailPage() {
  const { id } = useParams();
  const { user, api } = useAuth();
  const [ticket, setTicket] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);
  const [suggestion, setSuggestion] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (id) {
      fetchTicketDetails();
      fetchAuditLogs();
    }
  }, [id]);

  const fetchTicketDetails = async () => {
    try {
      const response = await api.get(`/tickets/${id}`);
      setTicket(response.data.ticket);
      
      // Fetch AI suggestion if available
      if (response.data.ticket.agentSuggestion) {
        try {
          const suggestionResponse = await api.get(`/agent/suggestion/${id}`);
          setSuggestion(suggestionResponse.data.suggestion);
        } catch (error) {
          console.error('Failed to load AI suggestion');
        }
      }
    } catch (error) {
      toast.error('Failed to load ticket details');
    }
  };

  const fetchAuditLogs = async () => {
    try {
      const response = await api.get(`/tickets/${id}/audit`);
      setAuditLogs(response.data.auditLogs);
    } catch (error) {
      console.error('Failed to load audit logs');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const badges = {
      open: 'bg-blue-100 text-blue-800',
      triaged: 'bg-yellow-100 text-yellow-800',
      waiting_human: 'bg-orange-100 text-orange-800',
      resolved: 'bg-green-100 text-green-800',
      closed: 'bg-gray-100 text-gray-800'
    };
    return badges[status] || badges.open;
  };

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleString();
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  if (!ticket) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-gray-900">Ticket Not Found</h2>
          <p className="text-gray-600 mt-2">The ticket you're looking for doesn't exist.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{ticket.title}</h1>
            <div className="mt-2 flex items-center space-x-4 text-sm text-gray-600">
              <span>Category: {ticket.category}</span>
              <span>•</span>
              <span>Created: {formatTimestamp(ticket.createdAt)}</span>
              <span>•</span>
              <span className={`px-2 py-1 rounded-full text-xs ${getStatusBadge(ticket.status)}`}>
                {ticket.status.replace('_', ' ')}
              </span>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Original Ticket */}
          <div className="bg-white shadow rounded-lg p-6">
            <div className="flex items-center space-x-3 mb-4">
              <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center text-white text-sm font-semibold">
                {ticket.createdBy?.name?.charAt(0) || 'U'}
              </div>
              <div>
                <h3 className="font-medium text-gray-900">{ticket.createdBy?.name}</h3>
                <p className="text-sm text-gray-500">{formatTimestamp(ticket.createdAt)}</p>
              </div>
            </div>
            <div className="prose max-w-none">
              <p className="text-gray-700 whitespace-pre-wrap">{ticket.description}</p>
            </div>
          </div>

          {/* AI Suggestion */}
          {suggestion && (
            <div className="bg-gradient-to-r from-purple-50 to-blue-50 border border-purple-200 rounded-lg p-6">
              <div className="flex items-center space-x-2 mb-4">
                <div className="w-8 h-8 bg-purple-500 rounded-full flex items-center justify-center">
                  <span className="text-white text-sm font-bold">AI</span>
                </div>
                <div>
                  <h3 className="font-medium text-gray-900">AI Suggestion</h3>
                  <p className="text-sm text-gray-600">
                    Confidence: {Math.round(suggestion.confidence * 100)}% | 
                    Category: {suggestion.predictedCategory} |
                    {suggestion.autoClosed ? ' Auto-closed' : ' Needs review'}
                  </p>
                </div>
              </div>
              <div className="bg-white rounded-md p-4">
                <p className="text-gray-700 whitespace-pre-wrap">{suggestion.draftReply}</p>
              </div>
            </div>
          )}

          {/* Replies */}
          {ticket.replies && ticket.replies.length > 0 && (
            <div className="space-y-4">
              <h3 className="text-lg font-semibold text-gray-900">Replies</h3>
              {ticket.replies.map((reply, index) => (
                <div key={index} className="bg-white shadow rounded-lg p-6">
                  <div className="flex items-center space-x-3 mb-4">
                    <div className={`w-8 h-8 rounded-full flex items-center justify-center text-white text-sm font-semibold ${
                      reply.authorType === 'system' ? 'bg-green-500' : 
                      reply.authorType === 'agent' ? 'bg-blue-500' : 'bg-gray-500'
                    }`}>
                      {reply.authorType === 'system' ? 'AI' : 
                       reply.author?.name?.charAt(0) || reply.authorType.charAt(0).toUpperCase()}
                    </div>
                    <div>
                      <h4 className="font-medium text-gray-900">
                        {reply.authorType === 'system' ? 'AI System' : reply.author?.name}
                      </h4>
                      <p className="text-sm text-gray-500">{formatTimestamp(reply.timestamp)}</p>
                    </div>
                  </div>
                  <div className="prose max-w-none">
                    <p className="text-gray-700 whitespace-pre-wrap">{reply.content}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Ticket Info */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Ticket Information</h3>
            <dl className="space-y-3">
              <div>
                <dt className="text-sm font-medium text-gray-500">Status</dt>
                <dd className={`mt-1 text-sm px-2 py-1 rounded-full inline-block ${getStatusBadge(ticket.status)}`}>
                  {ticket.status.replace('_', ' ')}
                </dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Category</dt>
                <dd className="mt-1 text-sm text-gray-900 capitalize">{ticket.category}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Priority</dt>
                <dd className="mt-1 text-sm text-gray-900 capitalize">{ticket.priority || 'Medium'}</dd>
              </div>
              {ticket.assignee && (
                <div>
                  <dt className="text-sm font-medium text-gray-500">Assigned to</dt>
                  <dd className="mt-1 text-sm text-gray-900">{ticket.assignee.name}</dd>
                </div>
              )}
            </dl>
          </div>

          {/* Audit Trail */}
          {auditLogs.length > 0 && (
            <div className="bg-white shadow rounded-lg p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Activity Timeline</h3>
              <div className="space-y-3">
                {auditLogs.slice(0, 10).map((log, index) => (
                  <div key={index} className="text-sm">
                    <div className="flex justify-between items-start">
                      <span className="text-gray-900 font-medium">
                        {log.action.replace(/_/g, ' ').toLowerCase()}
                      </span>
                      <span className="text-gray-500 text-xs">
                        {formatTimestamp(log.timestamp)}
                      </span>
                    </div>
                    {log.meta && Object.keys(log.meta).length > 0 && (
                      <div className="text-gray-600 text-xs mt-1">
                        {log.meta.confidence && `Confidence: ${Math.round(log.meta.confidence * 100)}%`}
                        {log.meta.predicted_category && ` | Category: ${log.meta.predicted_category}`}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
