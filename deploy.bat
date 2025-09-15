@echo off
echo Pushing updates to GitHub repo: eekvul-app

cd /d "c:\Users\lucco\OneDrive\Desktop\dirmacs projeccts\eekvul\method 01"

echo Adding all changes...
git add .

echo Committing changes...
git commit -m "Add Render deployment configuration and production optimizations"

echo Pushing to eekvul-app repository...
git remote set-url origin https://github.com/Varun031204/eekvul-app.git
git push origin main

echo.
echo ✅ Successfully pushed to GitHub!
echo.
echo Next steps:
echo 1. Go to render.com
echo 2. Create new Web Service
echo 3. Connect to eekvul-app repository
echo 4. Use the render.yaml configuration
echo.
pause