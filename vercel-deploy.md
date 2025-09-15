# Deploy to Vercel

## 1. Install Vercel CLI
```bash
npm i -g vercel
```

## 2. Deploy
```bash
cd "method 01"
vercel --prod
```

## 3. Add Custom Domain
1. Go to Vercel dashboard
2. Project Settings → Domains
3. Add: `eekvul.dirmacs.com`
4. Configure DNS:

```
Type: CNAME
Name: eekvul
Value: cname.vercel-dns.com
```

## 4. Environment Variables
Add in Vercel dashboard → Settings → Environment Variables:
- Copy from your `.env` file

## Benefits
- Instant deployments
- Global CDN
- Automatic HTTPS
- No cold starts