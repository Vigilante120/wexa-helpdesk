const mongoose = require('mongoose');
const bcrypt = require('bcryptjs');
const User = require('../src/models/User');
const Ticket = require('../src/models/Ticket');
const Article = require('../src/models/Article');

const MONGO_URI = process.env.MONGO_URI || 'mongodb://mongo:27017/helpdesk';

const seedData = async () => {
  try {
    console.log('🌱 Starting database seed...');
    
    await mongoose.connect(MONGO_URI);
    
    // Clear existing data
    await User.deleteMany({});
    await Ticket.deleteMany({});
    await Article.deleteMany({});

    // Create users
    const users = [
      {
        name: 'Admin User',
        email: 'admin@wexa.ai',
        password: await bcrypt.hash('admin123', 10),
        role: 'admin'
      },
      {
        name: 'Agent User',
        email: 'agent@wexa.ai',
        password: await bcrypt.hash('agent123', 10),
        role: 'agent'
      },
      {
        name: 'Test User',
        email: 'user@wexa.ai',
        password: await bcrypt.hash('user123', 10),
        role: 'user'
      }
    ];

    const savedUsers = await User.insertMany(users);
    console.log('✅ Users created:', savedUsers.length);

    // Create articles
    const articles = [
      {
        title: 'How to Process Refunds',
        body: 'To process a refund: 1. Verify the order details 2. Check refund policy 3. Issue refund through payment system',
        tags: ['billing', 'refund', 'payment'],
        status: 'published'
      },
      {
        title: 'Shipping Tracking Issues',
        body: 'For shipping problems: 1. Check tracking number 2. Contact carrier 3. Provide alternative solutions',
        tags: ['shipping', 'tracking', 'delivery'],
        status: 'published'
      }
    ];

    await Article.insertMany(articles);
    console.log('✅ Articles created');

    // Create sample tickets
    const userObj = savedUsers.find(u => u.role === 'user');
    const tickets = [
      {
        title: 'Cannot reset my password',
        description: 'The password reset link is not working. I click the link but it says expired.',
        category: 'tech',
        createdBy: userObj._id,
        status: 'open'
      },
      {
        title: 'Where is my package?',
        description: 'I ordered a laptop 2 weeks ago. Tracking shows shipped but no updates.',
        category: 'shipping',
        createdBy: userObj._id,
        status: 'open'
      },
      {
        title: 'App shows 500 error on login',
        description: 'Every time I try to log into the mobile app, I get a 500 server error.',
        category: 'tech',
        createdBy: userObj._id,
        status: 'open'
      }
    ];

    await Ticket.insertMany(tickets);
    console.log('✅ Tickets created');

    console.log('🎉 Database seeded successfully!');
    console.log('📝 Test accounts:');
    console.log('   Admin: admin@wexa.ai / admin123');
    console.log('   Agent: agent@wexa.ai / agent123');
    console.log('   User:  user@wexa.ai / user123');

    process.exit(0);
  } catch (error) {
    console.error('❌ Seed error:', error);
    process.exit(1);
  }
};

seedData();
