import multiprocessing
import os

bind = os.getenv('GUNICORN_BIND', '127.0.0.1:8000')
workers = int(os.getenv('GUNICORN_WORKERS', multiprocessing.cpu_count() * 2 + 1))
threads = int(os.getenv('GUNICORN_THREADS', '2'))
timeout = 120
accesslog = '-'
errorlog = '-'
chdir = os.getenv('WMDB_CHDIR', '/var/www/waste-management-database/backend')
wsgi_app = 'config.wsgi:application'
