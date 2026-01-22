# Prompt Intelligence Engine - Full Stack

## 📋 Architecture

```
Frontend (Next.js) ─────→ Backend API (FastAPI) ─────→ PIE Engine ─────→ OpenRouter LLMs
Port 3000              Port 8000                    Python Core
```

## 🚀 Quick Start

### 1. Backend Setup

```bash
# Install API dependencies
pip install fastapi uvicorn python-multipart

# Run FastAPI server
python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

API docs available at: http://localhost:8000/docs

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

Frontend available at: http://localhost:3000

## 🎯 Features

### 💬 Chat Interface

- Execute PIE pipeline via web UI
- Real-time execution metrics
- Detailed execution timeline
- Agent reasoning transparency

### 🛡️ Injection Detection

- Analyze text for prompt injection attacks
- 5 threat levels (NONE, LOW, MEDIUM, HIGH, CRITICAL)
- Pattern matching with 15+ detection rules
- Quick test cases for demonstration

### 📚 Prompt Registry

- View all prompt versions for each agent
- Track quality scores & execution metrics
- Compare versions side-by-side
- Identify best-performing prompts

## 🔑 Environment Variables

**Backend** (`.env`):

```
OPENROUTER_API_KEY=your_key_here
USE_REAL_LLM=1  # Optional: use mock by default
```

**Frontend** (`.env.local`):

```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 📊 API Endpoints

### Orchestration

- `POST /execute` - Run full PIE pipeline
- `GET /health` - Server health check

### Security

- `POST /analyze/injection` - Analyze text for injection attempts

### Prompts

- `POST /prompts/register` - Register new prompt version
- `GET /prompts/{agent_name}` - List versions
- `GET /prompts/{agent_name}/best` - Get best version
- `POST /prompts/compare` - Compare versions
- `POST /prompts/{agent_name}/{version_id}/metrics` - Update metrics

## 🏗️ Project Structure

```
├── api/
│   └── main.py                 # FastAPI application
├── frontend/
│   ├── app/
│   │   ├── layout.tsx          # Root layout
│   │   ├── page.tsx            # Home page
│   │   └── globals.css         # Global styles
│   ├── components/
│   │   ├── Dashboard.tsx       # Main navigation
│   │   ├── ChatInterface.tsx   # Chat UI
│   │   ├── InjectionDetector.tsx # Security demo
│   │   └── PromptRegistry.tsx  # Registry viewer
│   ├── lib/
│   │   └── api.ts             # API client
│   └── package.json
├── prompt_intelligence_engine/  # Core PIE system
└── example.py                  # Python examples
```

## 🔄 Data Flow

1. **User Input** → Frontend
2. **API Request** → FastAPI Backend
3. **Orchestration** → PIE Engine
4. **LLM Calls** → OpenRouter
5. **Response** → Frontend Display

## 🎨 Frontend Technologies

- **Framework**: Next.js 14 (React 18)
- **Styling**: Tailwind CSS
- **API Client**: Axios
- **Type Safety**: TypeScript

## 🔧 API Technologies

- **Framework**: FastAPI
- **Server**: Uvicorn
- **CORS**: Enabled for localhost:3000
- **Response Format**: JSON

## 📈 Development Workflow

### Backend Development

```bash
cd api
python -m uvicorn main:app --reload
```

### Frontend Development

```bash
cd frontend
npm run dev
```

### Run Both Concurrently

```bash
# Terminal 1
python -m uvicorn api.main:app --reload

# Terminal 2
cd frontend && npm run dev
```

## 🧪 Testing

### Test API

```bash
# API docs at http://localhost:8000/docs
# Swagger UI with interactive testing
```

### Test Frontend

```bash
cd frontend
npm test
```

## 🚢 Deployment

### Deploy Backend (FastAPI)

```bash
# Using Gunicorn
pip install gunicorn
gunicorn api.main:app -w 4 -b 0.0.0.0:8000

# Using Docker
docker build -t pie-api .
docker run -p 8000:8000 pie-api
```

### Deploy Frontend (Next.js)

```bash
cd frontend
npm run build
npm start
```

Or deploy to Vercel:

```bash
vercel deploy
```

## 🔐 Security Notes

1. **API Key**: Never commit `OPENROUTER_API_KEY` to version control
2. **CORS**: Configure allowed origins for production
3. **Input Validation**: Backend validates all inputs
4. **Rate Limiting**: Consider adding rate limiting for production
5. **Authentication**: Add API authentication if needed

## 📝 Example Workflows

### 1. Test Injection Defense

1. Go to "Security" tab
2. Click test cases or enter custom text
3. View threat analysis and patterns detected

### 2. Compare Prompts

1. Go to "Registry" tab
2. Select an agent
3. View all versions and best performer
4. Compare quality scores and execution counts

### 3. Run Full Pipeline

1. Go to "Chat" tab
2. Enter a prompt
3. Click "Execute Pipeline"
4. View execution timeline and metrics

## 🐛 Troubleshooting

### API Connection Failed

- Check backend is running: `python -m uvicorn api.main:app --reload`
- Verify `NEXT_PUBLIC_API_URL` in frontend config
- Check CORS settings in `api/main.py`

### No LLM Response

- Verify `OPENROUTER_API_KEY` is set
- Check if using mock mode (default)
- Set `USE_REAL_LLM=1` to enable API calls

### Build Errors

- Clear `node_modules`: `rm -rf node_modules && npm install`
- Clear `.next`: `rm -rf .next`
- Restart development server

## 📚 Documentation

- [README.md](../README.md) - Project overview
- [ARCHITECTURE.md](../ARCHITECTURE.md) - System design
- [QUICKSTART.md](../QUICKSTART.md) - Quick reference
- [API Docs](http://localhost:8000/docs) - Interactive API documentation

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test locally
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details
