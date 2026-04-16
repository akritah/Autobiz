# Frontend Documentation

## 🎯 Project Overview

The AutoBiz AI Business Manager frontend is a modern Next.js 14 dashboard built with React 18 and Tailwind CSS. It provides a comprehensive interface for managing autonomous AI agents across your business.

## 📦 Tech Stack

- **Framework**: Next.js 14.1.0
- **UI Library**: React 18
- **Styling**: Tailwind CSS 3.3.0 + PostCSS
- **Icons**: Lucide React
- **HTTP Client**: Axios
- **Animation**: Framer Motion
- **Charts**: Recharts
- **Language**: TypeScript 5

## 🏗️ Project Structure

```
src/
├── app/                    # Next.js app directory
│   ├── layout.tsx         # Root layout with sidebar
│   ├── page.tsx           # Dashboard home page
│   ├── globals.css        # Global styles
│   ├── agents/            # Agent management
│   ├── chat/              # AI chat interface
│   ├── login/             # Authentication page
│   ├── reports/           # Business reports
│   └── settings/          # Integrations & settings
├── components/            # Reusable components
│   ├── Sidebar.tsx        # Navigation sidebar
│   ├── AgentCard.tsx      # Agent card component
│   ├── AgentActions.tsx   # Agent actions & audit
│   └── ProtectedRoute.tsx # Route protection
├── lib/
│   ├── api.ts             # API client & endpoints
│   └── auth-context.tsx   # Authentication context
└── hooks/                 # Custom React hooks
```

## 🚀 Getting Started

### Prerequisites
- Node.js 18+
- npm or yarn

### Installation

```bash
cd frontend
npm install
```

### Configure Environment

Create `.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Development Server

```bash
npm run dev
```

Visit `http://localhost:3000`

## 📄 Pages Overview

### 1. **Login Page** (`/login`)
- Email and password authentication
- Form validation
- Error handling
- Session persistence using localStorage
- Smooth transitions

### 2. **Dashboard** (`/`)
- Executive overview with KPIs
- Real-time metrics display
- Revenue projection chart
- Activity stream
- Performance indicators

### 3. **AI Co-founder Chat** (`/chat`)
- Interactive conversational interface
- Message history with conversations
- Real-time thinking states
- Auto-scrolling message feed
- Keyboard shortcuts (Enter to send)
- Agent coordination interface

### 4. **Agent Team Management** (`/agents`)
- View all autonomous agents
- Real-time agent status monitoring
- Agent performance metrics
- Configure agent settings
- View execution logs
- Trigger global business analysis
- Activity feed

### 5. **Business Reports** (`/reports`)
- Generated business reports
- AI-generated insights
- Filter and search reports
- Download reports
- Schedule automated reports
- Report generation from AI agents

### 6. **Settings & Integrations** (`/settings`)
- Connect/disconnect integrations
- Supported integrations:
  - Shopify (sales data sync)
  - Stripe (revenue monitoring)
  - Google Analytics 4 (web traffic)
  - SendGrid (email automation)
- System security settings
- Multi-agent autonomy toggle
- Data retention policies
- API key management

## 🔐 Authentication

### How It Works

1. User logs in with credentials
2. Backend validates and returns JWT token
3. Token stored in localStorage
4. Axios interceptors attach token to requests
5. Protected routes redirect to login if unauthorized

### Protected Routes

All routes except `/login` are protected. Accessing without token redirects to login page.

## 🌐 API Integration

### Available Endpoints

**Authentication**
- `POST /auth/login` - User login
- `POST /auth/logout` - User logout

**Dashboard**
- `GET /dashboard/summary` - Get summary metrics
- `GET /dashboard/metrics` - Get detailed metrics

**Agents**
- `GET /agents` - List all agents
- `POST /agents/chat` - Send message to chat
- `GET /agents/status` - Get agent statuses
- `POST /agents/{id}/execute` - Execute agent task

**Reports**
- `GET /reports` - List reports
- `GET /reports/{id}` - Get specific report
- `POST /reports/generate` - Generate new report

**Integrations**
- `GET /integrations` - List integrations
- `POST /integrations/{service}/connect` - Connect service
- `POST /integrations/{service}/disconnect` - Disconnect service
- `GET /integrations/{service}/status` - Get status

**Chat**
- `POST /chat` - Send message
- `GET /chat/conversations` - Get conversations
- `GET /chat/conversations/{id}` - Get conversation

## 🎨 Design System

### Color Palette
- **Primary**: `#3b82f6` (Blue)
- **Secondary**: `#10b981` (Emerald)
- **Accent**: `#8b5cf6` (Purple)
- **Background**: `#0f172a` (Dark slate)
- **Foreground**: `#f8fafc` (Light slate)

### Components

#### Buttons
- Primary: Blue background
- Secondary: Outlined style
- Loading: Spinner animation
- Disabled: Reduced opacity

#### Cards
- Glass-morphism with blur effect
- Border: white/10 opacity
- Hover: Border color animation
- Shadow: Subtle glow effect

#### Input Fields
- Dark background with focus ring
- Icon support
- Accessible labels
- Auto-complete disabled

## 🔄 State Management

### Authentication
- Uses localStorage for persistence
- Axios interceptors for automatic token handling
- Protected route wrapper component

### Page State
- React hooks (useState, useRef, useEffect)
- Local state for forms and UI
- No external state management needed (yet)

## 📱 Responsive Design

All pages are responsive:
- Mobile: Single column
- Tablet: Two columns
- Desktop: Multi-column grid

Breakpoints:
- `md`: 768px
- `lg`: 1024px

## ⚡ Performance Features

- Next.js image optimization
- Code splitting per route
- Lazy component loading
- Font optimization (Inter)
- CSS-in-JS with Tailwind

## 🛠️ Development Tasks

### Available Scripts

```bash
npm run dev      # Start dev server
npm run build    # Build for production
npm start        # Start production server
npm run lint     # Run ESLint
```

### Building Components

Follow this pattern:
```tsx
'use client'  // If component needs interactivity

import { useState } from 'react'
import { Icon } from 'lucide-react'

export default function ComponentName() {
  const [state, setState] = useState()
  
  return (
    <div>...</div>
  )
}
```

## 🐛 Common Issues

### Issue: "Cannot find module"
**Solution**: Check imports use `@/` alias

### Issue: Tailwind classes not working
**Solution**: 
- Check `tailwind.config.ts` has correct content paths
- Run `npm run build` to regenerate

### Issue: API calls failing
**Solution**:
- Verify `.env.local` has correct `NEXT_PUBLIC_API_URL`
- Check backend is running
- Verify token in localStorage

## 🚀 Deployment

### Build
```bash
npm run build
```

### Environment Variables (Production)
```env
NEXT_PUBLIC_API_URL=https://api.yourdomain.com
```

### Deploy
- Vercel: Connect GitHub repo
- Docker: Use provided Dockerfile
- Manual: Run `npm start` on server

## 📚 Additional Resources

- [Next.js Docs](https://nextjs.org/docs)
- [React Docs](https://react.dev)
- [Tailwind CSS](https://tailwindcss.com)
- [Lucide Icons](https://lucide.dev)

## 🤝 Contributing

1. Create feature branch: `git checkout -b feature/name`
2. Make changes
3. Test thoroughly
4. Submit PR

## 📝 License

Part of AutoBiz AI Business Manager
