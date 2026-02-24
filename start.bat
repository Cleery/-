@echo off
cd ruoyi-fastapi-backend
call conda activate ruoyi-fastapi
python app.py --env=dev
