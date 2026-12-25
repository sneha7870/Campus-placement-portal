# Campus Placement Portal

A Flask web app for campus placements: students register with CGPA and backlogs,
see company drives, check eligibility automatically, and apply. Admin can add drives.

## Tech
Python · Flask · SQLite (SQL) · HTML/CSS · Docker

## Run locally
```bash
pip install -r requirements.txt
python app.py
```
Open http://localhost:5000

## Run with Docker
```bash
docker build -t placement-portal .
docker run -p 5000:5000 placement-portal
```

## Features
- Student register/login with hashed passwords
- Company drives with CGPA/backlog eligibility rules
- One-click apply, duplicate applications prevented
- Admin page to add new drives
