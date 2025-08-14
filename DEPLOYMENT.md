# Deployment Guide for Eekvul

## Render Deployment

### Prerequisites
1. GitHub account
2. Render account (free tier available)

### Steps

1. **Push to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/yourusername/eekvul.git
   git push -u origin main
   ```

2. **Deploy on Render**
   - Go to [render.com](https://render.com)
   - Click "New +" → "Web Service"
   - Connect your GitHub repository
   - Use these settings:
     - **Name**: eekvul
     - **Environment**: Python 3
     - **Build Command**: `pip install -r requirements.txt`
     - **Start Command**: `gunicorn --bind 0.0.0.0:$PORT app:app`
     - **Instance Type**: Free (or paid for better performance)

3. **Environment Variables** (Optional)
   - `FLASK_ENV`: `production`
   - `PYTHON_VERSION`: `3.11.0`

### Alternative: Using render.yaml
If you have `render.yaml` in your repo, Render will automatically use those settings.

### Troubleshooting

**Common Issues:**
1. **Gunicorn not found**: Make sure `gunicorn==21.2.0` is in requirements.txt
2. **Port binding**: App automatically uses `$PORT` environment variable
3. **Memory issues**: Use paid tier for better performance with large datasets
4. **Build timeout**: Reduce dependencies or use Docker deployment

**Local Testing:**
```bash
# Install dependencies
pip install -r requirements.txt

# Test with gunicorn locally
gunicorn --bind 0.0.0.0:5000 app:app

# Or run normally
python app.py
```

### Performance Notes
- Free tier has limited resources
- Consider upgrading for production use
- Data persistence requires external storage (database/cloud storage)
- Current setup uses in-memory storage which resets on deployment

### Security Considerations
- Add environment variables for sensitive data
- Use HTTPS in production
- Consider rate limiting for API endpoints
- Validate all user inputs