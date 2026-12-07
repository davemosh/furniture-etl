@echo off
cd /d "C:\Users\User\Desktop\furniture etl"
".venv\Scripts\python.exe" pipeline.py >> pipeline_log.txt 2>&1