# Finnish Learning Game Backend

A modular, scalable backend for a Finnish language learning game built with FastAPI and Supabase.

## 🏗️ Architecture

The backend is organized in a modular structure for scalability and maintainability:

```
backend2/
├── app/
│   ├── api/            # API routes
│   │   └── v1/         # Version 1 endpoints
│   │       ├── auth.py # Authentication endpoints
│   │       └── api.py  # Main API router
│   ├── core/           # Core configurations
│   │   └── config.py   # Settings management
│   ├── database/       # Database connections
│   │   └── connection.py
│   ├── models/         # Data models
│   │   └── user.py     # User models
│   ├── repositories/   # Database operations
│   │   └── user_repository.py
│   ├── services/       # Business logic
│   │   └── auth_service.py
│   └── main.py         # FastAPI application
├── requirements.txt    # Python dependencies
├── setup.py           # Setup script
├── test_backend.py    # Test script
└── run_server.bat     # Windows run script
```

## 🚀 Setup

### Local Development

#### 1. Prerequisites

- Python 3.8+
- Windows PowerShell (for Windows users)

#### 2. Installation

Run the setup script:
```bash
py setup.py
```

This will:
- Create a virtual environment
- Install all dependencies
- Create necessary configuration files

#### 3. Environment Variables

Create a `.env` file in the root directory:
```env
# Supabase Configuration
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_anon_key

# Gemini API Configuration
GEMINI_API_KEY=your_gemini_api_key

# Application Configuration
APP_NAME=Finnish Learning Game Backend
APP_VERSION=1.0.0
DEBUG=True
HOST=0.0.0.0
PORT=8000
```

### Production Deployment

#### Render Deployment

1. **Fork/Clone this repository**
2. **Connect to Render:**
   - Go to [Render Dashboard](https://dashboard.render.com)
   - Click "New +" → "Web Service"
   - Connect your GitHub repository
   - Select the repository: `Yegmina/PowerWordsBackend`

3. **Configure Environment Variables in Render:**
   - `SUPABASE_URL`: Your Supabase project URL
   - `SUPABASE_KEY`: Your Supabase anon key
   - `GEMINI_API_KEY`: Your Gemini API key
   - `DEBUG`: `false`
   - `HOST`: `0.0.0.0`
   - `PORT`: `8000`

4. **Deploy Settings:**
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Python Version**: 3.11.0

5. **Click "Create Web Service"**

Your API will be available at: `https://your-app-name.onrender.com`

## 🏃 Running the Backend

### Option 1: Using the run script (Windows)
```bash
run_server.bat
```

### Option 2: Manual activation
```bash
# Activate virtual environment
venv\Scripts\activate

# Run the server
py -m uvicorn app.main:app --reload
```

### Option 3: Direct run
```bash
venv\Scripts\python -m uvicorn app.main:app --reload
```

## 📡 API Endpoints

### Authentication

#### POST `/api/v1/auth/login`
Login or create new user.

**Request Body:**
```json
{
  "login_id": "optional_existing_id"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Login successful",
  "login_id": "generated_or_existing_id",
  "user_id": "uuid",
  "is_new_user": false
}
```

**Behavior:**
- If `login_id` is not provided: Creates new user with generated login_id
- If `login_id` is provided: Checks if user exists
  - Exists: Updates last login and returns success
  - Not exists: Returns 404 error

### Translation

#### POST `/api/v1/translation/translate`
Translate words between languages with intelligent fallback.

**Request Body:**
```json
{
  "original_language": "fi",
  "translated_language": "en",
  "word": "kiitos",
  "context": "optional context for better translation",
  "user_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Authentication:**
- `user_id` must be a valid UUID that exists in the database
- Invalid or non-existent user IDs will return `401 Unauthorized`
- Users must be created via the `/api/v1/auth/login` endpoint first

**Response:**
```json
{
  "success": true,
  "translations": ["thank you", "thanks"],
  "source_word": "kiitos",
  "source_language": "fi",
  "target_language": "en",
  "message": "optional status message"
}
```

**Translation Logic:**
1. Check database for existing translations
2. Try normalized versions (lowercase, remove symbols, etc.)
3. If not found, use Gemini AI for translation
4. Save new translations for future use

**Priority System:**
- Verified translations always have highest priority
- Context-matching translations are prioritized
- Usage count affects ranking
- Returns maximum 2 translations

#### GET `/api/v1/translation/languages`
Get list of supported languages.

**Response:**
```json
{
  "languages": [
    {"code": "fi", "name": "Finnish"},
    {"code": "en", "name": "English"},
    ...
  ]
}
```

### Health Checks

- `GET /` - Root endpoint with app info
- `GET /health` - Application health status
- `GET /api/v1/auth/health` - Auth service health
- `GET /api/v1/translation/health` - Translation service health

### API Documentation

- `GET /docs` - Interactive API documentation (Swagger UI)
- `GET /redoc` - Alternative API documentation

## 🧪 Testing

### Test Authentication:
```bash
py test_backend.py
```

This will test:
- Health endpoints
- New user creation
- Existing user login
- Invalid login handling
- API documentation availability

### Test Translation:
```bash
py test_translation.py
```

This will test:
- Translation health endpoint
- Supported languages
- Basic word translations
- Context-aware translations
- Word normalization
- Multiple translations
- Error handling

### Test Components Without Server:
```bash
venv\Scripts\python test_direct.py
```

This will test:
- Module imports
- Configuration loading
- Model creation
- Service initialization
- API structure

## 🗃️ Database Schema

### Users Table
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY,
    login_id VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_login TIMESTAMPTZ,
    game_stats JSONB DEFAULT '{}'::jsonb
);
```

### Game Stats Structure
```json
{
  "games_played": 0,
  "words_learned": 0,
  "correct_guesses": 0,
  "total_guesses": 0,
  "spells_cast": 0,
  "monsters_defeated": 0,
  "highest_streak": 0,
  "current_streak": 0
}
```

### Translation Tables
For each language pair (e.g., `translations_fi_en`):
```sql
CREATE TABLE translations_fi_en (
    id UUID PRIMARY KEY,
    source_word VARCHAR(500) NOT NULL,
    target_word VARCHAR(500) NOT NULL,
    usage_count INTEGER DEFAULT 0,
    context TEXT,
    priority INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by UUID,
    is_verified BOOLEAN DEFAULT FALSE,
    INDEX idx_source_word (source_word),
    INDEX idx_verified (is_verified),
    INDEX idx_usage (usage_count DESC)
);
```

**Translation Features:**
- Multi-step word normalization (case, symbols, spaces)
- Context-aware translations (ready for future vector embeddings)
- Usage tracking and priority system
- Verified vs. AI-generated translations
- Support for multiple translations per word

### Creating Translation Tables

Run the SQL script in Supabase SQL editor:
```bash
database/create_tables.sql
```

This will:
- Create translation tables for fi_en and en_fi
- Add necessary indexes for performance
- Insert initial verified translations
- Create translation statistics view

## 🔧 Development

### Adding New Features

1. **New Model**: Add to `app/models/`
2. **New Repository**: Add to `app/repositories/`
3. **New Service**: Add to `app/services/`
4. **New Route**: Add to `app/api/v1/` and include in `api.py`

### Code Structure Guidelines

- **Models**: Pydantic models for data validation
- **Repositories**: Database operations only
- **Services**: Business logic and orchestration
- **Routes**: HTTP endpoint definitions
- **Core**: Configuration and utilities

## 🔒 Security Notes

⚠️ **CRITICAL SECURITY UPDATE**: API keys have been removed from the codebase for security.

### 🛡️ **User Validation (NEW)**
- **Translation API**: Now requires valid `user_id` that exists in the database
- **Authentication**: Invalid user IDs return `401 Unauthorized` 
- **Rate Limiting**: Prepared for future implementation of call limits per user
- **Security**: Prevents unauthorized access to translation services

### ✅ **Security Measures Implemented:**

1. **No hardcoded API keys** - All keys are now loaded from environment variables
2. **Environment-based configuration** - Use `.env` file for local development
3. **Placeholder values** - Setup script creates `.env` with placeholder values
4. **Clear instructions** - Users must manually add their API keys

### 🔧 **How to Configure API Keys:**

1. **Run the setup script:**
   ```bash
   py setup.py
   ```

2. **Edit the `.env` file** with your actual API keys:
   ```env
   SUPABASE_URL=https://your-project.supabase.co
   SUPABASE_KEY=your_supabase_anon_key
   GEMINI_API_KEY=your_gemini_api_key
   ```

3. **Get your API keys:**
   - **Supabase**: https://supabase.com/dashboard/project/[your-project]/settings/api
   - **Gemini**: https://makersuite.google.com/app/apikey

### 🛡️ **Additional Security Recommendations:**

1. **Never commit `.env` files** to version control
2. **Enable Row Level Security (RLS)** in Supabase
3. **Configure proper CORS origins**
4. **Use service keys only on the backend**
5. **Implement proper authentication/authorization**
6. **Regularly rotate API keys**

## 🚀 Next Steps

This backend is ready for:

1. **Word Dictionary Management**
   - Add routes for personal dictionary CRUD operations
   - Implement word pair storage (Finnish-English)

2. **Game Statistics**
   - Track spell usage
   - Monitor learning progress
   - Leaderboard functionality

3. **Book Reading Integration**
   - Store reading progress
   - Manage clicked words
   - Analytics on learning patterns

4. **Gameplay Features**
   - Spell activation endpoints
   - Monster battle logic
   - Score tracking

## 📝 License

This project is part of the Finnish Learning Game and follows the same license terms.

## 🔗 Links

- **GitHub Repository**: [https://github.com/Yegmina/PowerWordsBackend](https://github.com/Yegmina/PowerWordsBackend)
- **API Documentation**: Available at `/docs` when running
- **Supabase Dashboard**: [https://supabase.com/dashboard](https://supabase.com/dashboard)
- **Gemini API**: [https://makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey)
