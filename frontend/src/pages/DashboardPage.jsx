import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

export default function DashboardPage() {
  const { user, api } = useAuth();
  const [stats, setStats] = useState({
    total: 0,
    open: 0,
    triaged: 0,
    resolved: 0,
    waitingHuman: 0
  });
  const [recentTickets, setRecentTickets] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      setLoading(true);
      
      // Fetch recent tickets
      const ticketsResponse = await api.get('/tickets?limit=5');
      const tickets = ticketsResponse.data.tickets;
      
      setRecentTickets(tickets);
      
      // Calculate stats from tickets
      const allTicketsResponse = await api.get('/tickets?limit=1000');
      const allTickets = allTicketsResponse.data.tickets;
      
      const statsData = {
        total: allTickets.length,
        open: allTickets.filter(t => t.status === 'open').length,
        triaged: allTickets.filter(t => t.status === 'triaged').length,
        waitingHuman: allTickets.filter(t => t.status === 'waiting_human').length,
        resolved: allTickets.filter(t => ['resolved', 'closed'].includes(t.status)).length,
      };
      
      setStats(statsData);
      
    } catch (error) {
      console.error('Failed to load dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const StatCard = ({ title, value, color, description }) => (
    <div className="bg-white overflow-hidden shadow rounded-lg">
      <div className="p-5">
        <div className="flex items-center">
          <div className="flex-shrink-0">
            <div className={`h-8 w-8 ${color} rounded-full flex items-center justify-center`}>
              <span className="text-white font-bold">{value}</span>
            </div>
          </div>
          <div className="ml-5 w-0 flex-1">
            <dl>
              <dt className="text-sm font-medium text-gray-500 truncate">{title}</dt>
              <dd className="text-lg font-medium text-gray-900">{value}</dd>
              {description && (
                <dd className="text-sm text-gray-500">{description}</dd>
              )}
            </dl>
          </div>
        </div>
      </div>
    </div>
  );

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

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="md:flex md:items-center md:justify-between mb-8">
        <div className="flex-1 min-w-0">
          <h2 className="text-2xl font-bold leading-7 text-gray-900 sm:text-3xl sm:truncate">
            Welcome back, {user?.name}!
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Here's what's happening with your support tickets today.
          </p>
        </div>
        {user?.role === 'user' && (
          <div className="mt-4 flex md:mt-0 md:ml-4">
            <Link
              to="/tickets"
              className="ml-3 inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700"
            >
              Create Ticket
            </Link>
          </div>
        )}
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4 mb-8">
        <StatCard
          title="Total Tickets"
          value={stats.total}
          color="bg-blue-500"
          description="All time"
        />
        <StatCard
          title="Open Tickets"
          value={stats.open}
          color="bg-yellow-500"
          description="Awaiting triage"
        />
        <StatCard
          title="Waiting for Human"
          value={stats.waitingHuman}
          color="bg-orange-500"
          description="Need agent review"
        />
        <StatCard
          title="Resolved"
          value={stats.resolved}
          color="bg-green-500"
          description="Completed tickets"
        />
      </div>

      {/* Recent Tickets */}
      <div className="bg-white shadow overflow-hidden sm:rounded-md">
        <div className="px-4 py-5 sm:px-6 border-b border-gray-200">
          <h3 className="text-lg leading-6 font-medium text-gray-900">
            Recent Tickets
          </h3>
          <p className="mt-1 max-w-2xl text-sm text-gray-500">
            Your latest support tickets and their current status.
          </p>
        </div>
        <ul className="divide-y divide-gray-200">
          {recentTickets.length === 0 ? (
            <li className="px-4 py-8 text-center text-gray-500">
              No tickets found. {user?.role === 'user' && 'Create your first ticket to get started!'}
            </li>
          ) : (
            recentTickets.map((ticket) => (
              <li key={ticket.id}>
                <Link 
                  to={`/tickets/${ticket._id}`}
                  className="block hover:bg-gray-50 px-4 py-4 sm:px-6"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-blue-600 truncate">
                        {ticket.title}
                      </p>
                      <p className="text-sm text-gray-500 truncate">
                        {ticket.description.substring(0, 100)}...
                      </p>
                      <div className="mt-2 flex items-center text-sm text-gray-500">
                        <span>Category: {ticket.category}</span>
                        <span className="mx-2">•</span>
                        <span>Created: {new Date(ticket.createdAt).toLocaleDateString()}</span>
                      </div>
                    </div>
                    <div className="ml-4 flex-shrink-0">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getStatusBadge(ticket.status)}`}>
                        {ticket.status.replace('_', ' ')}
                      </span>
                    </div>
                  </div>
                </Link>
              </li>
            ))
          )}
        </ul>
        
        {recentTickets.length > 0 && (
          <div className="bg-gray-50 px-4 py-3 text-right sm:px-6">
            <Link
              to="/tickets"
              className="text-sm font-medium text-blue-600 hover:text-blue-500"
            >
              View all tickets →
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
