# Deploy to Render

## 1. Prepare Your Repository
1. Push your code to GitHub
2. Ensure these files are in your root directory:
   - `requirements.txt` ✅
   - `Procfile` ✅ 
   - `app.py` ✅

## 2. Deploy on Render
1. Go to https://render.com
2. Sign up with GitHub
3. Click "New +" → "Web Service"
4. Connect your GitHub repository
5. Configure:
   - **Name**: eekvul
   - **Environment**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn --bind 0.0.0.0:$PORT app:app`

## 3. Add Custom Domain
1. In Render dashboard → Settings → Custom Domains
2. Add: `eekvul.dirmacs.com`
3. Render will provide DNS records

## 4. DNS Configuration
Add these records to your domain provider (dirmacs.com):

```
Type: CNAME
Name: eekvul
Value: [render-provided-url].onrender.com
```

## 5. Environment Variables
Add in Render dashboard → Environment:
- Any API keys from your `.env` file
- Database URLs if using external DB

## 6. SSL Certificate
- Render provides free SSL automatically
- Your site will be available at https://eekvul.dirmacs.com