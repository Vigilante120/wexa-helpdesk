# Wexa AI Helpdesk 🤖

A fully-featured AI-powered support ticket management system that automates triage, categorization, and response generation using an integrated AI agent worker.

![AI Helpdesk Demo](https://img.shields.io/badge/Status-Production%20Ready-brightgreen) ![Docker](https://img.shields.io/badge/Docker-Enabled-blue) ![AI Powered](https://img.shields.io/badge/AI-Powered-orange)

## 🚀 Key Features

### 🎯 AI-Powered Automation
- **Smart Ticket Classification** - Automatically categorizes tickets (billing, technical, shipping, other)
- **Intelligent Response Generation** - Creates contextual replies using knowledge base
- **Auto-Resolution** - Closes tickets automatically based on configurable confidence thresholds
- **Knowledge Retrieval** - Finds relevant support articles for each ticket

### 👥 Role-Based Access Control
- **Admin** - Full system access, knowledge base management, AI configuration
- **Agent** - Ticket management, customer support, AI suggestion review
- **User** - Ticket creation, status tracking, reply management

### 📊 Comprehensive Management
- **Ticket Lifecycle** - Create, update, reply, resolve, and track tickets
- **Knowledge Base** - Article management with full-text search
- **Audit Trail** - Complete activity timeline with AI workflow transparency
- **Dashboard Analytics** - Real-time statistics and ticket status overview

## 🛠️ Technology Stack

| Component | Technology |
|-----------|------------|
| **Frontend** | React 18, Tailwind CSS, Vite |
| **Backend** | Node.js, Express.js, JWT Authentication |
| **Database** | MongoDB with Mongoose ODM |
| **Cache** | Redis for session management |
| **AI Agent** | Python FastAPI, OpenAI API integration |
| **DevOps** | Docker, Docker Compose |

## ⚡ Quick Start

### Prerequisites
- Docker & Docker Compose
- Git

### 1. Clone Repository
```bash
git clone https://github.com/yourusername/wexa-helpdesk.git
cd wexa-helpdesk
```

### 2. Launch Services
```bash
# Build and start all containers
docker-compose build
docker-compose up -d

# Verify services are running
docker-compose ps
```

### 3. Initialize Database
```bash
# Seed with demo data
docker-compose exec backend npm run seed
```

### 4. Access Application
🌐 **Frontend:** http://localhost:5173

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@wexa.ai | admin123 |
| Agent | agent@wexa.ai | agent123 |
| User | user@wexa.ai | user123 |

## 📁 Project Architecture

```
wexa-helpdesk/
├── backend/              # Node.js API server
│   ├── src/
│   │   ├── models/       # MongoDB schemas
│   │   ├── routes/       # API endpoints
│   │   ├── middleware/   # Auth & validation
│   │   └── index.js      # Server entry point
│   └── scripts/seed.js   # Database seeding
├── frontend/             # React application
│   ├── src/
│   │   ├── components/   # Reusable UI components
│   │   ├── pages/        # Route pages
│   │   ├── contexts/     # State management
│   │   └── utils/        # Helper functions
├── agent-worker/         # Python AI service
│   ├── agents/           # AI processing logic
│   ├── models/           # Data models
│   └── main.py           # FastAPI server
└── docker-compose.yml    # Container orchestration
```

## 🤖 AI Workflow

1. **Ticket Creation** → User submits support ticket
2. **Classification** → AI categorizes and assigns confidence score
3. **Knowledge Retrieval** → Searches relevant support articles
4. **Response Generation** → Creates contextual draft reply
5. **Decision Making** → Auto-resolves or escalates based on confidence
6. **Audit Logging** → Records complete workflow for transparency

## 📊 Demo Scenarios

### High-Confidence Auto-Resolution
```
Title: "Double charged for subscription"
Category: Billing (85% confidence)
Result: Auto-resolved with refund process instructions
```

### Low-Confidence Human Escalation
```
Title: "Complex technical integration issue"
Category: Technical (45% confidence)
Result: Escalated to human agent for review
```

## ⚙️ Configuration

### AI Settings (Admin Panel)
- **Confidence Threshold:** Minimum score for auto-resolution (default: 78%)
- **Auto-Close Toggle:** Enable/disable automatic ticket closure
- **Category Weights:** Adjust classification sensitivity per category

### Environment Variables
```bash
# Backend Configuration
MONGO_URI=mongodb://mongo:27017/helpdesk
REDIS_URL=redis://redis:6379
JWT_SECRET=your-secure-secret-key

# AI Agent Configuration
OPENAI_API_KEY=your-openai-key
CONFIDENCE_THRESHOLD=0.78
AUTO_CLOSE_ENABLED=true
```

## 🔧 Development

### Backend Development
```bash
cd backend
npm install
npm run dev
```

### Frontend Development
```bash
cd frontend
npm install
npm run dev
```

### AI Agent Development
```bash
cd agent-worker
pip install -r requirements.txt
uvicorn main:app --reload
```

## 📈 Performance & Monitoring

- **Health Checks:** All services include health monitoring endpoints
- **Logging:** Structured logging with request tracing
- **Error Handling:** Comprehensive error catching and user feedback
- **Database Indexing:** Optimized queries for ticket and article search

## 🧪 Testing

```bash
# Test API health
curl http://localhost:8080/health

# Test AI classification
curl -X POST http://localhost:8000/api/agent/classify \
  -H "Content-Type: application/json" \
  -d '{"text":"I need a refund for my order"}'

# Check database connectivity
docker-compose exec mongo mongosh helpdesk --eval "db.stats()"
```

## 🚀 Production Deployment

For production deployment:

1. **Security:** Update all default passwords and secrets
2. **SSL/TLS:** Configure HTTPS with proper certificates
3. **Database:** Use MongoDB Atlas or dedicated MongoDB cluster
4. **Caching:** Configure Redis clustering for high availability
5. **Monitoring:** Add APM tools like New Relic or DataDog
6. **Scaling:** Use container orchestration (Kubernetes, Docker Swarm)

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OpenAI for AI capabilities
- MongoDB for database solutions
- Docker for containerization
- React & Node.js communities

## 📞 Support

For questions or support, please create an issue on GitHub or contact the development team.

---

**Built with ❤️ for efficient customer support automation**