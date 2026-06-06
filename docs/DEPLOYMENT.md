# VPS Deployment Guide (MySQL + Gunicorn + Nginx + SSL)

## Server requirements

- Ubuntu 22.04+ or similar Linux VPS
- Python 3.11+, MySQL 8+, Nginx
- Domain pointed to server IP

## 1. Install system packages

```bash
sudo apt update
sudo apt install python3-pip python3-venv nginx mysql-server certbot python3-certbot-nginx
```

## 2. MySQL database

```bash
sudo mysql < /var/www/waste-management-database/scripts/create_mysql_db.sql
```

Edit passwords in the SQL script first.

## 3. Application setup

```bash
sudo mkdir -p /var/www/waste-management-database
sudo chown $USER:www-data /var/www/waste-management-database
git clone <your-repo> /var/www/waste-management-database
cd /var/www/waste-management-database
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env: DB_ENGINE=mysql, DJANGO_DEBUG=False, SECRET_KEY, ALLOWED_HOSTS
cd backend
python manage.py migrate
python manage.py seed_roles
python manage.py seed_basics
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

## 4. Gunicorn systemd service

```bash
sudo cp deploy/systemd/wmdb-gunicorn.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now wmdb-gunicorn
```

## 5. Nginx

```bash
sudo cp deploy/nginx/wmdb.conf /etc/nginx/sites-available/wmdb
sudo ln -s /etc/nginx/sites-available/wmdb /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

Update `server_name` and paths in `wmdb.conf`.

## 6. SSL (Let's Encrypt)

```bash
sudo certbot --nginx -d example.com -d www.example.com
```

Set in `.env`:

```
SECURE_SSL_REDIRECT=True
```

## 7. Automated backups

Backups are written to `backend/backups/`.

```bash
sudo cp deploy/systemd/wmdb-backup.service deploy/systemd/wmdb-backup.timer /etc/systemd/system/
sudo systemctl enable --now wmdb-backup.timer
```

Manual backup:

```bash
cd backend && python manage.py run_backup --type=manual
```

Or from the dashboard: **Run backup** (System Administrator).

For MySQL, `mysqldump` must be installed and credentials in `.env` must match.

## 8. Frontend API URL (production)

If the UI is served from the same domain as Nginx, update `frontend/js/config.js`:

```javascript
const API_BASE = '/api';
```

## 9. Firewall

```bash
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw enable
```
