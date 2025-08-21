const mongoose = require('mongoose');
const winston = require('winston');

const logger = winston.createLogger({
  level: 'info',
  format: winston.format.combine(
    winston.format.timestamp(),
    winston.format.json()
  ),
  transports: [
    new winston.transports.Console(),
    new winston.transports.File({ filename: 'logs/app.log' })
  ]
});

const connectDB = async () => {
  try {
    const mongoUri = process.env.MONGO_URI || 'mongodb://localhost:27017/helpdesk';

    await mongoose.connect(mongoUri);

    logger.info('✅ MongoDB connected successfully');

    // Create indexes
    await createIndexes();

  } catch (error) {
    logger.error('❌ MongoDB connection failed:', error);
    process.exit(1);
  }
};

const createIndexes = async () => {
  try {
    const User = require('./models/User');
    const Article = require('./models/Article');
    const Ticket = require('./models/Ticket');

    // Ensure text indexes exist
    await Article.createIndexes();
    await Ticket.createIndexes();
    await User.createIndexes();

    logger.info('✅ Database indexes created');
  } catch (error) {
    logger.error('❌ Index creation failed:', error);
  }
};

module.exports = { connectDB, logger };
