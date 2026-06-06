# First-Time Setup Checklist

Use this after cloning the project or before handing the system to ECD staff.

## 1. Environment

```powershell
cd c:\Users\ICTSUPPORT\OneDrive\Desktop\waste-management-database
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` for MySQL (`DB_ENGINE=mysql`). SQLite is used when `DB_ENGINE=sqlite` or `.env` is missing.

### MySQL on Windows (local)

MySQL Server 8.0 is already supported. From the project root:

```powershell
pip install -r requirements.txt
copy .env.example .env
.\scripts\setup_mysql.ps1 -RootPassword "YOUR_MYSQL_ROOT_PASSWORD"
```

The script will:

1. Create database `waste_management_db` and user `wmdb_user`
2. Update `.env` with MySQL settings
3. Run `migrate` and `setup_dev`

Default app password in `.env.example` is `your_secure_password`; the setup script uses `EcdWmdb2026!` unless you pass `-DbPassword`.

Ensure the **MySQL80** Windows service is running before setup.

Manual SQL (optional):

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < scripts\create_mysql_db.sql
```

Then set `DB_ENGINE=mysql` in `.env` and run `python manage.py migrate` from `backend/`.

## 2. Database and reference data

```powershell
cd backend
python manage.py migrate
python manage.py setup_dev
```

`setup_dev` seeds roles, reference data, application layer (2.2), database layer (2.3), and **six key system modules** with navigation links.

## 3. Admin account and role

```powershell
python manage.py createsuperuser
python manage.py runserver
```

1. Open http://127.0.0.1:8000/admin/
2. Go to **Users** → your superuser
3. Set **Role** to **System Administrator** (`system_admin`)
4. Ensure **Is account active** is checked
5. Save

Without a role, the web app may block reports, imports, and some writes even for superusers on non-admin routes (superuser still bypasses most API checks via `HasRolePermission`).

## 4. Run the web application

**Terminal 1 — API:**

```powershell
cd backend
python manage.py runserver
```

**Terminal 2 — UI:**

```powershell
cd frontend
python -m http.server 5173
```

Open http://127.0.0.1:5173 and sign in with your superuser credentials.

## 5. Behaviour already configured

| Area | Behaviour |
|------|-----------|
| **settings.py** | `.env` loaded after `BASE_DIR` is defined |
| **File uploads** | `MultiPartParser` and `FormParser` enabled for resources and imports |
| **Waste records** | Any logged-in user can **view**; **create/edit/delete** needs `can_manage_waste_data` |
| **Complaints** | Anyone can **submit** (POST); **view list** needs login; **edit/delete** needs `can_manage_complaints` |
| **Enquiries** | Public **submit** (POST); other actions require login |
| **API URL (frontend)** | Port `5173` / `5500` → `http://127.0.0.1:8000/api`; production same host → `/api` |

## 6. Role reference

| Role code | Typical use |
|-----------|-------------|
| `system_admin` | Full access, backups, user management |
| `ecd_officer` | National data, reports, imports |
| `provincial_officer` | Province-level data |
| `municipal_officer` | Municipal complaints and waste |
| `data_entry` | Waste data entry and import |
| `contractor` | Collection records |
| `stakeholder` | Read-only reports |
| `public` | Minimal access (complaints via public form) |

Re-run seeds anytime:

```powershell
python manage.py seed_roles
python manage.py seed_basics
```

## 7. Production (VPS)

See [DEPLOYMENT.md](DEPLOYMENT.md) for Gunicorn, Nginx, SSL, and automated backups to `backend/backups/`.
