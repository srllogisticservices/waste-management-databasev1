# ECD Waste Management Database — Schema Overview

## Architecture Layers

### Key System Modules (`core`)

Six primary modules structure the ECD platform navigation and scope:

| # | Module | Code |
|---|--------|------|
| 1 | Site Administration | `site_administration` |
| 2 | Core System | `core_system` |
| 3 | Geography | `geography` |
| 4 | Waste Data | `waste_data` |
| 5 | Stakeholder Data Collection | `stakeholder_data_collection` |
| 6 | Monitoring and Reporting | `monitoring_reporting` |

- **KeySystemModule** — module name and description  
- **SystemModuleLink** — screens/routes under each module  

Seed: `python manage.py seed_key_system_modules`  
API: `GET /api/key-system-modules/`  
UI: sidebar grouped by module; overview at `#/system-modules`

### Architecture registry (`core`)

Stored in the database for documentation, navigation, and admin:

| Layer | Model | Seed command |
|-------|--------|----------------|
| **2.2 Application Layer** | `ApplicationModule` | `seed_application_modules` |
| **2.3 Database Layer** | `DatabaseStorageDomain` | `seed_database_layer` |

- **SystemLayer** — layer title, section number, description (MySQL in production)
- **ApplicationModule** — 12 application-layer modules
- **DatabaseStorageDomain** — 14 data domains (users, geography, waste, permits, audit, etc.)

API: `GET /api/system-layers/`, `GET /api/application-modules/`, `GET /api/database-domains/`

**Database management UI:** `GET /api/database-management/overview/` (live record counts per domain, engine info, backups), `POST /api/database-management/backup/`

| Layer | Implementation |
|-------|----------------|
| User Interface | React + Bootstrap (`frontend/`) |
| Application | Django + Django REST Framework (`backend/`) |
| Database | MySQL (production) / SQLite (development) |
| File Storage | `backend/media/` (local); extend to S3/Azure for cloud |
| Reporting | Dashboard API + PDF/Excel/CSV export (`reporting/`) |
| Security | JWT auth, RBAC roles, audit logs, SSL-ready settings |

## Entity Relationship Summary

### Geography (`geography`)
- **Province** → **Municipality** → **Ward** → **Zone** / **Community**
- **DisposalSite** (landfill, transfer, recycling) linked to province/municipality

### Users (`accounts`)
- **Role** — 8 ECD roles with permission flags
- **User** — extends Django user with role, province, municipality
- **UserActivityLog** — login and activity tracking

### Waste Data (`waste_data`)
- **WasteType** → **WasteRecord** (quantity, source, disposal, location)
- **WasteRecordAttachment** — supporting documents

### Projects (`projects`)
- **Project** — budget, status, progress, completion report
- **ProjectActivity**, **ProjectOutput**

### Profiles (`profiles`)
- **ProvincialProfile**, **MunicipalProfile**
- **WasteFacilityInfo** per municipality

### Contractors (`contractors`)
- **Contractor** → **Vehicle**
- **CollectionRoute** → **CollectionSchedule**, **CollectionRecord**
- **LandfillDeliveryRecord**

### Complaints (`complaints`)
- **ComplaintCategory** → **Complaint** → **ComplaintResponse**
- **Enquiry** — public/stakeholder enquiries

### Permits (`permits`)
- **PermitType** → **PermitLicense** → **PermitDocument**

### Enforcement (`enforcement`)
- **IllegalDumpingSite** → photos, inspections, notices, penalties, follow-ups

### Resources (`resources`)
- **ResourceCategory** → **PublicationResource**

### Audit (`audit`)
- **AuditLog**, **DataChangeHistory**, **BackupRecord**

## API Base URL

All REST resources: `http://localhost:8000/api/`

Key endpoints:
- `POST /api/auth/login/` — JWT token
- `GET /api/dashboard/summary/` — KPI dashboard
- `GET /api/export/waste-records/?format=csv|xlsx|pdf`
- `GET /api/maps/markers/?layer=all|complaints|illegal-dumping|disposal-sites`
- `GET /api/import/modules/` — list importable modules
- `GET /api/import/{module}/template/?format=csv|xlsx`
- `POST /api/import/{module}/upload/` — multipart file upload
- `POST /api/backups/run/` — trigger manual backup (admin)
- Resource routers: `/api/waste-records/`, `/api/complaints/`, `/api/permits/`, etc.

## Role Codes

| Code | Role |
|------|------|
| `system_admin` | System Administrator |
| `ecd_officer` | ECD Officer |
| `provincial_officer` | Provincial Officer |
| `municipal_officer` | Municipal Council Officer |
| `data_entry` | Data Entry Officer |
| `contractor` | Contractor |
| `stakeholder` | Stakeholder |
| `public` | Public User |
