# AI Business Manager – Autonomous AI Co-founder System

The **AI Business Manager** is a next-generation SaaS platform that empowers business owners with an autonomous team of AI agents. It doesn't just provide data—it makes decisions and executes tasks across marketing, sales, finance, and operations.

---

## ⚡ QUICK START

### 🚀 Run Everything with One Command

**Windows (PowerShell):**
```bash
# Double-click start.bat
# OR run in PowerShell:
.\start.ps1
```

**Windows (Command Prompt):**
```bash
start.bat
```

**Linux/Mac:**
```bash
chmod +x start.sh
./start.sh
```

This will automatically:
✅ Start FastAPI backend on `http://localhost:8000`
✅ Start Next.js frontend on `http://localhost:3000`
✅ Install dependencies if needed
✅ Set up Python virtual environment

Then open **http://localhost:3000** in your browser!

---

## 🏗️ SYSTEM ARCHITECTURE

```mermaid
graph TD
    User((User)) <--> Frontend[Next.js Dashboard]
    Frontend <--> API[FastAPI Backend]
    
    subgraph "AI Multi-Agent System (CrewAI)"
        CEO[CEO Agent]
        Market[Marketing Agent]
        Sales[Sales Agent]
        Finance[Finance Agent]
        Ops[Operations Agent]
        
        CEO --- Market
        CEO --- Sales
        CEO --- Finance
        CEO --- Ops
    end
    
    API <--> CEO
    CEO <--> Memory[(FAISS/RAG Memory)]
    CEO <--> DB[(PostgreSQL)]
    
    CEO <--> Integrations{Integrations Layer}
    Integrations --> Stripe[Stripe]
    Integrations --> Shopify[Shopify]
    Integrations --> GA[Google Analytics]
    Integrations --> Email[Email Service]
```

### Components:
- **Frontend**: A modern dashboard for business oversight and AI interaction.
- **Backend**: Orchestrates agents, manages users, and handles database operations.
- **CrewAI Core**: A collection of specialized agents that collaborate on complex tasks.
- **Approval Layer**: A human-in-the-loop system for AI-driven actions (e.g., sending emails, triggering workflows).
- **RAG Memory**: Stores historical context to improve decision-making over time.

---

## 🚀 GETTING STARTED

### Prerequisites:
- Python 3.12+
- Node.js 18+
- Docker & Docker Compose (optional)
- Optional Groq or Gemini API key for hosted agent execution

### Local Setup:
1. **Clone the repository.**
2. **Backend Setup:**
   ```bash
   cd backend
   pip install -r requirements.txt
   python -m app.models.init_db
   python -m app.models.seed_db
   python -m uvicorn main:app --reload
   ```
3. **Frontend Setup:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
4. **Environment Variables:**
   Copy `.env.example` to `.env` and fill in your API keys.

## DEPLOYMENT

Render deployment is defined in [render.yaml](./render.yaml). Follow
[DEPLOYMENT.md](./DEPLOYMENT.md) for the separate FastAPI and Next.js service
configuration, PostgreSQL setup, HTTPS CORS values, and required environment
variables.

The current deployment is structurally ready but not fully production-ready:
user-created datasets and FAISS memory are process-local, live third-party
integrations are not implemented, and authorization is not yet applied to
every business route. See [PROJECT_AUDIT.md](./PROJECT_AUDIT.md) and
[INTEGRATION_TEST_REPORT.md](./INTEGRATION_TEST_REPORT.md).

---

## 🔐 AUTHENTICATION
- **Default Login**: `admin@example.com` / `password`
- JWT-based authentication for all secure endpoints.

---

---

## 📅 ROADMAP
- [ ] Multi-tenant support
- [ ] Advanced predictive analytics
- [ ] Deeper CRM integrations (HubSpot, Salesforce)
- [ ] Real-time WebSocket updates for Agent Activity
