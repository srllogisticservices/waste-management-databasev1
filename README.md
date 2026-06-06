# ECD Waste Management Database

Secure, centralized, web-based platform for the Environmental Conservation Department (ECD) to manage waste data, monitor programs, track complaints and permits, support enforcement, coordinate stakeholders, and generate reports for national, regional, and international obligations.

## Technology Stack

| Component | Choice |
|-----------|--------|
| Frontend | HTML, CSS, JavaScript, Bootstrap (included); optional React + Vite |
| Backend | Django 5.2 + Django REST Framework |
| Database | MySQL (production) / SQLite (development default) |
| File storage | Local `backend/media/` (cloud-ready) |
| Reporting | PDF (ReportLab), Excel (openpyxl), CSV |
| Auth | JWT + role-based access control (8 roles) |
| Hosting | VPS / cloud (Gunicorn + Nginx + SSL) |

## Project Structure

```
waste-management-database/
├── backend/                 # Django application
│   ├── accounts/            # Users, roles, activity logs
│   ├── geography/           # Provinces, municipalities, wards, sites
│   ├── waste_data/          # Waste types and records
│   ├── projects/            # Project monitoring
│   ├── profiles/            # Provincial/municipal profiles
│   ├── contractors/         # Collection and contractor tracking
│   ├── complaints/          # Complaints and enquiries
│   ├── permits/             # Permits and licenses
│   ├── enforcement/         # Illegal dumping and enforcement
│   ├── resources/           # Publications and awareness materials
│   ├── reporting/           # Dashboards and exports
│   ├── audit/               # Audit trail and backups
│   └── api/                 # REST API routers
├── frontend/                # Bootstrap web UI
├── docs/DATABASE_SCHEMA.md  # Entity documentation
└── scripts/create_mysql_db.sql
```

## Quick Start (Development)

### 1. Backend

```powershell
cd backend
pip install -r ..\requirements.txt
copy ..\.env.example ..\.env
python manage.py migrate
python manage.py setup_dev
python manage.py createsuperuser
python manage.py runserver
```

In Django Admin, open **Users**, edit your account, and set **Role** to **System Administrator**.

API: http://127.0.0.1:8000/api/  
Admin: http://127.0.0.1:8000/admin/

Setup checklist: [docs/SETUP.md](docs/SETUP.md)

### 2. MySQL (Production)

1. Create database: `scripts/create_mysql_db.sql`
2. Set in `.env`:

```
DB_ENGINE=mysql
DB_NAME=waste_management_db
DB_USER=wmdb_user
DB_PASSWORD=your_secure_password
```

3. Run `python manage.py migrate`

### 3. Frontend (CRUD + Maps + Import)

Serve the web UI (sidebar navigation, data entry screens, GIS map, import wizard):

```powershell
cd frontend
python -m http.server 5173
```

Open http://127.0.0.1:5173 — log in, then use modules from the sidebar.

Set `CORS_ALLOWED_ORIGINS` in `.env` to include your frontend URL.

**Production VPS:** see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for Gunicorn, Nginx, SSL, and automated backups.

### 4. Optional React UI

When Node.js is installed:

```powershell
cd frontend
npm install
npm run dev
```

## Core Modules (Implemented)

- **User Management** — Roles, JWT login, permissions, activity logs
- **Waste Data** — Types, quantities, disposal, attachments, import/export admin
- **Project Monitoring** — Projects, activities, outputs
- **Provincial/Municipal Profiles** — Coverage, facilities, challenges
- **Contractor Tracking** — Routes, schedules, collection, landfill deliveries
- **Complaints & Enquiries** — Public submission + officer workflow
- **Permits & Licenses** — Types, renewal status, documents
- **Enforcement** — Illegal dumping, inspections, notices, penalties
- **Resources** — Publications and downloadable materials
- **Reporting** — Dashboard KPIs, waste trends, PDF/Excel/CSV export
- **Audit** — Audit logs, change history, backup records

## User Roles

Run `python manage.py seed_roles` to create:

System Administrator, ECD Officer, Provincial Officer, Municipal Council Officer, Data Entry Officer, Contractor, Stakeholder, Public User.

Assign roles to users in Django Admin.

## Security Checklist (VPS Deployment)

- Set `DJANGO_DEBUG=False` and a strong `DJANGO_SECRET_KEY`
- Enable `SECURE_SSL_REDIRECT=True` behind HTTPS
- Use MySQL with least-privilege DB user
- Configure Nginx + Gunicorn + SSL certificate
- Restrict `ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS`
- Schedule automatic backups to `backend/backups/`

## API Examples

```http
POST /api/auth/login/
{"username": "admin", "password": "..."}

GET /api/dashboard/summary/
Authorization: Bearer <token>

GET /api/export/waste-records/?format=xlsx
```

Full schema: [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md)
