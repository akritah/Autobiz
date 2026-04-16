# 🚀 AutoBiz AI - Quick Start Guides

## One-Command Startup

You can now run the entire AutoBiz application (both backend and frontend) with a **single command**!

---

## 🪟 Windows

### Option 1: Using Batch File (Simplest)
Just **double-click** the file:
```
start.bat
```

Or run in Command Prompt:
```cmd
start.bat
```

**What it does:**
- ✅ Kills any old Node processes
- ✅ Starts FastAPI backend on port 8000
- ✅ Starts Next.js frontend on port 3000
- ✅ Opens two terminal windows for each service

---

### Option 2: Using PowerShell (Recommended)
Run in PowerShell:
```powershell
.\start.ps1
```

If you get an execution policy error, run this first:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
.\start.ps1
```

**What it does:**
- ✅ Cleans up old processes
- ✅ Creates Python venv if needed
- ✅ Installs dependencies if needed
- ✅ Starts both services
- ✅ Shows colored status output
- ✅ Provides API documentation links

---

## 🐧 Linux / macOS

Run in Terminal:
```bash
chmod +x start.sh
./start.sh
```

**What it does:**
- ✅ Cleans up old processes
- ✅ Creates Python venv
- ✅ Installs npm dependencies
- ✅ Starts both backend and frontend
- ✅ Shows status information

---

## 📱 Access the Application

Once the scripts run, open your browser and go to:
```
http://localhost:3000
```

### API Documentation
Backend API docs available at:
```
http://localhost:8000/docs
```

---

## 📊 Service Ports

| Service | Port | URL |
|---------|------|-----|
| Frontend (Next.js) | 3000 | http://localhost:3000 |
| Backend (FastAPI) | 8000 | http://localhost:8000 |
| API Docs | 8000 | http://localhost:8000/docs |

---

## 🛑 Stopping Services

### Windows
- Close the terminal windows for each service
- Or press `Ctrl+C` in each window

### Linux/macOS
- Press `Ctrl+C` in the terminal
- Or run: `kill $BACKEND_PID $FRONTEND_PID`

---

## 🔧 Manual Startup (If Scripts Don't Work)

### Backend
```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt
python main.py
```

### Frontend (in another terminal)
```bash
cd frontend
npm install
npm run dev
```

---

## ⚙️ Troubleshooting

### Port 3000 Already in Use
Kill the process using the port:
```powershell
# Windows PowerShell
Get-Process -Id (Get-NetTCPConnection -LocalPort 3000).OwningProcess | Stop-Process -Force

# Windows Command Prompt
netstat -ano | findstr :3000
taskkill /PID [PID] /F
```

### Port 8000 Already in Use
```powershell
# Windows
netstat -ano | findstr :8000
taskkill /PID [PID] /F

# Linux/Mac
lsof -i :8000
kill -9 [PID]
```

### Python Virtual Environment Issues
```bash
cd backend
rm -r venv            # or remove venv folder manually
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### Node Modules Issues
```bash
cd frontend
rm -r node_modules    # or delete the folder manually
rm package-lock.json
npm install
```

---

## 📋 Login Credentials

**Default Login:**
- Email: `admin@example.com`
- Password: `password`

(Configure in backend for production)

---

## 🎯 Next Steps

1. ✅ Run the startup script
2. ✅ Open http://localhost:3000
3. ✅ Login with credentials
4. ✅ Explore the dashboard
5. ✅ Connect integrations in Settings
6. ✅ Chat with your AI co-founder
7. ✅ View agent team status
8. ✅ Generate reports

---

## 📚 Documentation

- [Frontend Guide](./frontend/FRONTEND_GUIDE.md) - UI components, pages, API integration
- [Backend README](./backend/README.md) - API endpoints, agent configuration
- [Main README](./README.md) - Project overview and architecture

---

## 💡 Tips

- Both services run simultaneously after script execution
- API automatically syncs with frontend
- Virtual environment and dependencies auto-detected
- Colored output helps identify server status
- Services can be stopped individually

---

## 🆘 Still Having Issues?

1. Check if Node.js is installed: `node --version`
2. Check if Python is installed: `python --version`
3. Verify ports are available: Use commands above
4. Check firewall settings
5. Run scripts with administrator privileges if needed

Happy coding! 🚀
