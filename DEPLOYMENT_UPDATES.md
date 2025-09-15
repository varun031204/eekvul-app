# Deployment Updates for Render

## Files Added/Modified:

### New Files:
1. **render.yaml** - Render deployment configuration
2. **vercel.json** - Alternative Vercel config
3. **render-deploy.md** - Detailed Render deployment guide
4. **vercel-deploy.md** - Vercel deployment guide
5. **keep_alive.py** - Script to prevent app sleeping
6. **deploy.bat** - Quick deployment script

### Modified Files:
1. **app.py** - Updated for production (debug mode based on environment)

## Key Changes:

### Production Optimization:
- Debug mode now controlled by FLASK_ENV environment variable
- Production-ready configuration

### Render Configuration:
- Automated build and start commands
- Environment variables setup
- Python 3.11 compatibility

### Custom Domain Setup:
- DNS configuration for eekvul.dirmacs.com
- SSL certificate automation
- CNAME record instructions

## Deployment Steps:
1. Run `deploy.bat` to push changes
2. Go to render.com and create Web Service
3. Connect to eekvul-app repository
4. Add environment variables (SUPABASE_URL, SUPABASE_KEY)
5. Add custom domain: eekvul.dirmacs.com
6. Configure DNS CNAME record

## Environment Variables Needed:
```
FLASK_ENV=production
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key
```