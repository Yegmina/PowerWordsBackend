# 🚀 Deployment Guide for Render

This guide will help you deploy the Finnish Learning Game Backend to Render.

## 📋 Prerequisites

1. **GitHub Account** with the repository: [https://github.com/Yegmina/PowerWordsBackend](https://github.com/Yegmina/PowerWordsBackend)
2. **Render Account** at [https://render.com](https://render.com)
3. **Supabase Project** with database configured
4. **Gemini API Key** from Google AI Studio

## 🔧 Step-by-Step Deployment

### 1. Prepare Your Repository

Make sure your code is pushed to GitHub:

```bash
# Initialize git (if not already done)
git init

# Add all files
git add .

# Commit changes
git commit -m "Initial commit: Finnish Learning Game Backend"

# Add remote repository
git remote add origin https://github.com/Yegmina/PowerWordsBackend.git

# Push to GitHub
git push -u origin main
```

### 2. Configure Render

1. **Go to Render Dashboard**
   - Visit [https://dashboard.render.com](https://dashboard.render.com)
   - Sign in with your account

2. **Create New Web Service**
   - Click "New +" button
   - Select "Web Service"

3. **Connect Repository**
   - Choose "Connect a repository"
   - Select your GitHub account
   - Choose the repository: `Yegmina/PowerWordsBackend`

4. **Configure Service Settings**
   - **Name**: `powerwords-backend` (or your preferred name)
   - **Environment**: `Python 3`
   - **Region**: Choose closest to your users
   - **Branch**: `main`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

### 3. Set Environment Variables

In the Render dashboard, add these environment variables:

| Variable | Value | Description |
|----------|-------|-------------|
| `SUPABASE_URL` | `https://your-project.supabase.co` | Your Supabase project URL |
| `SUPABASE_KEY` | `your_supabase_anon_key` | Your Supabase anon/public key |
| `GEMINI_API_KEY` | `your_gemini_api_key` | Your Gemini API key |
| `DEBUG` | `false` | Disable debug mode in production |
| `HOST` | `0.0.0.0` | Bind to all interfaces |
| `PORT` | `8000` | Port number (Render will override) |

### 4. Deploy

1. **Click "Create Web Service"**
2. **Wait for deployment** (usually 2-5 minutes)
3. **Check logs** for any errors

### 5. Verify Deployment

Once deployed, your API will be available at:
```
https://your-app-name.onrender.com
```

**Test endpoints:**
- Health check: `https://your-app-name.onrender.com/health`
- API docs: `https://your-app-name.onrender.com/docs`
- Login: `POST https://your-app-name.onrender.com/api/v1/auth/login`

## 🔍 Troubleshooting

### Common Issues

1. **Build Fails**
   - Check that `requirements.txt` exists
   - Verify Python version compatibility
   - Check build logs for specific errors

2. **Environment Variables Missing**
   - Ensure all required variables are set in Render
   - Check variable names match exactly (case-sensitive)

3. **Database Connection Issues**
   - Verify Supabase URL and key are correct
   - Check if Supabase project is active
   - Ensure database tables are created

4. **API Not Responding**
   - Check if service is running (green status)
   - Review application logs
   - Verify start command is correct

### Logs and Monitoring

- **View logs**: Go to your service → "Logs" tab
- **Monitor performance**: Use "Metrics" tab
- **Check status**: Service should show "Live" status

## 🔄 Updates and Maintenance

### Updating Your Application

1. **Push changes to GitHub**
   ```bash
   git add .
   git commit -m "Update description"
   git push origin main
   ```

2. **Render will automatically redeploy**
   - Monitor the deployment in Render dashboard
   - Check logs for any issues

### Environment Variable Updates

1. Go to your service in Render dashboard
2. Navigate to "Environment" tab
3. Update variables as needed
4. Service will restart automatically

## 🛡️ Security Considerations

1. **Never commit API keys** to GitHub
2. **Use environment variables** for all sensitive data
3. **Enable Row Level Security** in Supabase
4. **Configure CORS** for your Unity application
5. **Regularly rotate API keys**

## 📞 Support

- **Render Documentation**: [https://render.com/docs](https://render.com/docs)
- **Supabase Documentation**: [https://supabase.com/docs](https://supabase.com/docs)
- **FastAPI Documentation**: [https://fastapi.tiangolo.com](https://fastapi.tiangolo.com)

## 🎯 Next Steps

After successful deployment:

1. **Test all API endpoints** using the documentation
2. **Configure your Unity application** to use the new API URL
3. **Set up monitoring** and alerts
4. **Plan for scaling** as your user base grows
