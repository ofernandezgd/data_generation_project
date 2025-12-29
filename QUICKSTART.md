# ⚡ Quick Start Guide - Get Running in 5 Minutes

This is the **absolute quickest** way to get the Synthetic Data Generation app running.

## Step 1: Prerequisites

You need **two things**:
1. **Docker Desktop** - [Download here](https://docs.docker.com/get-docker/) (free)
2. **Google Gemini API Key** - [Get free key here](https://makersuite.google.com/app/apikey)

> 💡 **First time with Docker?** Just download and install Docker Desktop. No configuration needed!

---

## Step 2: Download the Project

```bash
git clone <repository-url>
cd data_generation_project
```

Or download as ZIP and extract it.

---

## Step 3: Add Your API Key

1. **Copy the example file:**
   ```bash
   cp config/env.example .env
   ```

2. **Open `.env` file** (use any text editor)

3. **Replace the placeholder** with your actual API key:
   ```
   GOOGLE_API_KEY=your_actual_api_key_here
   ```

4. **Save the file**

> 🔑 Don't have an API key yet? Get one free at [Google AI Studio](https://makersuite.google.com/app/apikey)

---

## Step 4: Start the App

In your terminal, run:
```bash
docker-compose up --build
```

**What to expect:**
- First time: Takes 2-3 minutes to download and build
- You'll see lots of text scrolling (that's normal!)
- Wait for: `"You can now view your Streamlit app in your browser"`

---

## Step 5: Open in Browser

Open your browser and go to:
```
http://localhost:8501
```

**Success indicators:**
- ✅ You see the app interface
- ✅ Sidebar shows "🟢 System Ready"
- ✅ No error messages

---

## 🎉 You're Done! Now What?

### Try Generating Data

1. Click on **"📊 Data Generation"** tab
2. Paste this example:
   ```sql
   CREATE TABLE employees (
       id SERIAL PRIMARY KEY,
       name VARCHAR(100),
       email VARCHAR(255),
       department VARCHAR(50),
       salary DECIMAL(10,2),
       hire_date DATE
   );
   ```
3. Set rows to **50**
4. Click **"Generate Data"**
5. Wait 10-20 seconds
6. Download the CSV file!

### Try Chatting with Data

1. Go to **"💬 Chat with Data"** tab
2. Select your generated dataset
3. Ask: *"Show me the average salary by department"*
4. See the results and charts!

---

## ⚠️ Common Issues

### "GOOGLE_API_KEY not found"
- **Fix**: Make sure you created the `.env` file and added your API key
- Check: `cat .env` should show your API key

### "Port already in use"
- **Fix**: Stop other apps using port 8501
- Or run: `lsof -ti:8501 | xargs kill -9`

### "Docker daemon not running"
- **Fix**: Open Docker Desktop application
- Wait for it to start (whale icon in menu bar)

### App is slow
- **Normal**: First data generation takes 20-30 seconds
- **Tip**: Start with 10-50 rows, not 1000

### Can't access localhost:8501
- **Check**: Docker is running (see containers in Docker Desktop)
- **Try**: `docker-compose ps` - should show 2 running services
- **Restart**: `docker-compose restart`

---

## 🛑 How to Stop

Press `Ctrl+C` in the terminal, then run:
```bash
docker-compose down
```

---

## 📖 Next Steps

- **For more details**: See [README.md](README.md)
- **For development**: See [SETUP_GUIDE.md](SETUP_GUIDE.md)
- **Example schemas**: Check the `schemas/` folder
- **Having issues?**: Check the Troubleshooting section in [README.md](README.md)

---

## 💡 Pro Tips

1. **Start small**: Generate 10-50 rows first to test
2. **Use examples**: The `schemas/` folder has ready-to-use DDL files
3. **Check health**: Always verify "🟢 System Ready" in sidebar
4. **Save your data**: Download CSV files for backup
5. **Be specific**: When chatting, ask clear questions like "Show me..." or "Calculate..."

---

## ❓ Still Stuck?

1. Check that Docker Desktop is running
2. Verify your `.env` file has the API key
3. Try: `docker-compose down -v && docker-compose up --build`
4. Look at the full [README.md](README.md) for detailed troubleshooting

**Happy data generating!** 🚀

