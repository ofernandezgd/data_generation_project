# 🔮 Synthetic Data Generation & Chat App

An application for generating synthetic data and conversing with data using natural language.

> 🚀 **New user? Complete beginner?** Check out [QUICKSTART.md](QUICKSTART.md) for the fastest 5-minute setup!
> 
> 📚 **Need help finding docs?** See [DOCUMENTATION_INDEX.md](DOCUMENTATION_INDEX.md) for a complete guide

---

## 🚀 Quick Start (Docker - Recommended)

**Prerequisites**: Docker and Docker Compose installed ([Get Docker](https://docs.docker.com/get-docker/))

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd data_generation_project
   ```

2. **Configure environment:**
   ```bash
   cp config/env.example .env
   ```
   
3. **Edit `.env` file** and add your Google Gemini API key:
   ```bash
   GOOGLE_API_KEY=your_actual_api_key_here
   ```
   
   > 🔑 **Get your API key**: Visit [Google AI Studio](https://makersuite.google.com/app/apikey) to create a free API key

4. **Start the application:**
   ```bash
   docker-compose up --build
   ```

5. **Open your browser:**
   ```
   http://localhost:8501
   ```

6. **Verify it's working**: You should see "🟢 System Ready" in the sidebar

---

## 💻 Alternative: Local Setup (Without Docker)

**Prerequisites**: Python 3.11+ and PostgreSQL installed

1. **Clone and navigate:**
   ```bash
   git clone <repository-url>
   cd data_generation_project
   ```

2. **Create virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r config/requirements.txt
   ```

4. **Setup PostgreSQL database:**
   ```bash
   # Create database
   createdb synthetic_data
   
   # Or using psql:
   psql -U postgres -c "CREATE DATABASE synthetic_data;"
   ```

5. **Configure environment:**
   ```bash
   cp config/env.example .env
   # Edit .env with your settings
   ```

6. **Run the application:**
   ```bash
   streamlit run src/core/app.py
   ```

---

## ⚙️ Configuration Details

### Required Environment Variables

| Variable | Description | How to Get | Required |
|----------|-------------|------------|----------|
| `GOOGLE_API_KEY` | Google Gemini API key | [Get it here](https://makersuite.google.com/app/apikey) | ✅ Yes |
| `DATABASE_URL` | PostgreSQL connection | Provided by Docker, or local setup | ✅ Yes |

### Optional Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `LANGFUSE_PUBLIC_KEY` | Langfuse monitoring | ❌ No |
| `LANGFUSE_SECRET_KEY` | Langfuse monitoring | ❌ No |
| `LANGFUSE_HOST` | Langfuse server URL | ❌ No |
| `LOG_LEVEL` | Logging level (DEBUG/INFO/WARNING/ERROR) | ❌ No (default: INFO) |
| `LOG_FORMAT` | Log format (simple/json) | ❌ No (default: simple) |

> 💡 **Note**: Langfuse is optional and used for monitoring AI interactions. The app works perfectly without it.

## 🔧 Features

- **Synthetic data generation** from DDL schemas
- **Chat with data** using natural language
- **Data visualization** with charts and graphs
- **Security system** against prompt injections
- **Data export** in CSV/ZIP formats
- **Langfuse integration** for monitoring

## 📊 Technologies

- **Frontend:** Streamlit
- **Backend:** Python, PostgreSQL
- **AI:** Google Gemini 2.0 Flash
- **Visualization:** Seaborn, Plotly
- **Monitoring:** Langfuse
- **Deployment:** Docker, Docker Compose

## 📁 Project Structure

```
SYNTHETIC_DATA_GENERATION/
├── src/                          # Application source code
│   ├── core/                     # Core components
│   │   ├── app.py               # Main Streamlit application
│   │   └── conversational_interface.py  # Chat interface
│   ├── ui/                      # UI components
│   │   └── ui_components.py     # User interface components
│   ├── database/                # Database operations
│   │   └── database.py          # Database manager
│   ├── generators/              # Data generators
│   │   ├── data_generator.py    # Synthetic data generator
│   │   ├── data_visualizer.py   # Data visualization
│   │   └── sql_generator.py     # SQL query generator
│   ├── parsers/                 # Parsers
│   │   └── ddl_parser.py        # DDL schema parser
│   └── security/                # Security
│       └── guardrails.py        # Injection protection system
├── config/                      # Configuration files
│   ├── requirements.txt         # Python dependencies
│   └── env.example             # Environment variables example
├── schemas/                     # DDL schemas for testing
│   ├── library_schema.sql       # Library schema
│   ├── restaurant_schema.sql    # Restaurant schema
│   └── sample_schema.sql        # Sample schema
├── tests/                       # Tests (empty)
├── scripts/                     # Scripts
│   ├── setup.sh                # Setup script
│   └── start.sh                # Start script
├── docs/                        # Documentation
│   ├── README.md               # Main documentation
│   ├── QUICKSTART.md           # Quick start guide
│   ├── SUMMARY.md              # Project summary
│   └── TEST_SCHEMAS.md         # Test schemas description
├── docker-compose.yml           # Docker Compose configuration
└── Dockerfile                   # Docker image
```

## 🎯 How It Works

1. **Upload DDL Schema**: Upload or paste your database schema (CREATE TABLE statements)
2. **Configure Generation**: Set parameters like number of rows, temperature, and custom instructions
3. **Generate Data**: AI generates realistic synthetic data based on your schema
4. **Chat with Data**: Use natural language to query and analyze the generated data
5. **Visualize Results**: Get charts, graphs, and insights from your queries
6. **Export Data**: Download your synthetic data as CSV or ZIP files

## 🛡️ Security Features

- **Prompt Injection Detection**: Advanced guardrails against malicious prompts
- **SQL Injection Prevention**: Safe query generation and execution
- **Data Privacy**: All data processing happens locally in your environment
- **Audit Logging**: Complete traceability with Langfuse integration

## 🎬 First Steps After Starting

Once the app is running, here's what to do:

### 1. Generate Your First Dataset

1. Go to the **"📊 Data Generation"** tab
2. Paste a DDL schema (or use one from the `schemas/` folder):
   ```sql
   CREATE TABLE users (
       id SERIAL PRIMARY KEY,
       name VARCHAR(100) NOT NULL,
       email VARCHAR(255),
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```
3. Set the number of rows (e.g., 100)
4. Click **"Generate Data"**
5. Wait for the AI to generate realistic data
6. Download as CSV or view in the interface

### 2. Chat with Your Data

1. Switch to the **"💬 Chat with Data"** tab
2. Select your generated dataset
3. Ask questions like:
   - "Show me all users created in the last month"
   - "What's the distribution of users by email domain?"
   - "Create a chart of user signups over time"
4. View results, SQL queries, and visualizations

### 3. Check System Health

- Look at the sidebar for **"🟢 System Ready"** status
- Expand **"🏥 System Health"** to see detailed checks
- Verify database, API key, and monitoring status

---

## ❓ Troubleshooting

### App Won't Start

**Problem**: `docker-compose up` fails
```bash
# Solution 1: Check if ports are in use
lsof -i :8501  # Streamlit
lsof -i :5432  # PostgreSQL

# Solution 2: Clean and rebuild
docker-compose down -v
docker-compose up --build
```

**Problem**: "GOOGLE_API_KEY not found" error
```bash
# Solution: Verify .env file exists and has the key
cat .env | grep GOOGLE_API_KEY

# If missing, copy from example and edit:
cp config/env.example .env
nano .env  # Add your actual API key
```

### Database Connection Issues

**Problem**: "Database connection failed"
```bash
# Check if PostgreSQL is running
docker-compose ps

# Restart database container
docker-compose restart postgres

# Check database logs
docker-compose logs postgres
```

### API Key Issues

**Problem**: "Authentication failed" or "401 Unauthorized"

**Solution**: 
1. Verify your API key at [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Make sure there are no extra spaces in your `.env` file
3. Restart the application after updating the key

### Generation Fails

**Problem**: Data generation produces errors

**Solutions**:
- Start with fewer rows (try 10-50 first)
- Simplify your DDL schema
- Check that your schema is valid SQL
- Look at example schemas in the `schemas/` folder

### Port Already in Use

**Problem**: "Port 8501 is already allocated"

**Solution**:
```bash
# Find and kill process using port 8501
lsof -ti:8501 | xargs kill -9

# Or change the port in docker-compose.yml:
# ports:
#   - "8502:8501"  # Use 8502 instead
```

### Common First-Time Issues

| Issue | Solution |
|-------|----------|
| Docker not installed | [Install Docker Desktop](https://docs.docker.com/get-docker/) |
| Python version wrong | Use Python 3.11+ (`python --version`) |
| PostgreSQL not running | Use Docker setup (handles PostgreSQL automatically) |
| Slow data generation | Normal for first run; reduce row count |
| Connection timeout | Check internet connection (API calls to Gemini) |

---

## 📚 Documentation Guide

| Document | Who It's For | What's Inside |
|----------|--------------|---------------|
| **[QUICKSTART.md](QUICKSTART.md)** | 🚀 New Users | 5-min setup, absolute beginner guide |
| **[README.md](README.md)** | 👥 All Users | ← You are here - Complete overview |
| **[DOCUMENTATION_INDEX.md](DOCUMENTATION_INDEX.md)** | 📚 Everyone | Find any doc quickly, reading guide |
| **[SETUP_GUIDE.md](SETUP_GUIDE.md)** | 👨‍💻 Developers | Testing, contributing, dev tools |
| **[IMPROVEMENTS_SUMMARY.md](IMPROVEMENTS_SUMMARY.md)** | 🔧 Technical | What's new, infrastructure details |

**Quick Links**:
- 🆕 First time? → [QUICKSTART.md](QUICKSTART.md)
- 📖 Looking for something specific? → [DOCUMENTATION_INDEX.md](DOCUMENTATION_INDEX.md)
- 🐛 Having issues? → [Troubleshooting](#-troubleshooting)
- 💻 Want to contribute? → [SETUP_GUIDE.md](SETUP_GUIDE.md)
- ⚙️ Need to configure? → [Configuration Details](#%EF%B8%8F-configuration-details)

## 📖 Usage Examples

### Generate E-commerce Data
```sql
CREATE TABLE customers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(255),
    created_at TIMESTAMP
);

CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(id),
    total DECIMAL(10,2),
    order_date TIMESTAMP
);
```

### Chat with Your Data
- "Show me the top 10 customers by total spent"
- "What's the average order value by month?"
- "Create a chart showing sales trends"

## 🎯 Recent Improvements

The project has been enhanced with professional-grade development tooling and best practices:

- ✅ **Pre-commit hooks** - Automatic code formatting and linting
- ✅ **Comprehensive testing** - 50%+ test coverage with pytest
- ✅ **CI/CD pipeline** - GitHub Actions for automated testing and deployment
- ✅ **Health checks** - Monitoring endpoints for container orchestration
- ✅ **User-friendly errors** - Clear, actionable error messages
- ✅ **Structured logging** - JSON logs for production monitoring
- ✅ **Pinned dependencies** - Reproducible builds
- ✅ **Optimized Docker** - 60% smaller images with security hardening
- ✅ **Security scanning** - Automated vulnerability detection
- ✅ **Code quality tools** - Black, Ruff, mypy integration

📖 See [IMPROVEMENTS_SUMMARY.md](IMPROVEMENTS_SUMMARY.md) for detailed information.
📚 Check [SETUP_GUIDE.md](SETUP_GUIDE.md) for development instructions.

## 📝 License

MIT License
