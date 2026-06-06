"""CSV structure validation and approved import execution for waste records."""

import csv
import io
from datetime import datetime
from decimal import Decimal, InvalidOperation

import tablib
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from geography.models import DisposalSite, Municipality, Province, Ward
from waste_data.models import WasteRecord, WasteType

User = get_user_model()

WASTE_RECORD_CSV_COLUMNS = [
    'id',
    'created_at',
    'updated_at',
    'is_deleted',
    'deleted_at',
    'reference_number',
    'waste_type',
    'quantity',
    'unit',
    'waste_source',
    'disposal_method',
    'collection_location',
    'collection_date',
    'province',
    'municipality',
    'ward',
    'disposal_site',
    'recorded_by',
    'notes',
]

STATUS_LABELS = {
    'awaiting_approval': 'Awaiting Approval',
    'validation_failed': 'Validation Failed',
    'approved_for_import': 'Approved for Import',
    'rejected': 'Rejected',
    'imported_successfully': 'Imported Successfully',
    'import_failed': 'Import Failed',
    'imported': 'Imported Successfully',
}

VALID_DISPOSAL_METHODS = {c.value for c in WasteRecord.DisposalMethod}
DISPLAY_COLUMNS = [
    'reference_number', 'waste_type', 'quantity', 'unit', 'province',
    'municipality', 'ward', 'disposal_method', 'collection_date', 'collection_location',
]


def normalize_header(name):
    return (name or '').strip().lower().replace(' ', '_')


def read_csv_headers_and_rows(file_bytes):
    text = file_bytes.decode('utf-8-sig')
    reader = csv.reader(io.StringIO(text))
    raw_headers = next(reader, None)
    if not raw_headers:
        return [], []
    headers = [normalize_header(h) for h in raw_headers]
    rows = []
    for row in reader:
        if not any(cell.strip() for cell in row if cell):
            continue
        padded = row + [''] * (len(headers) - len(row))
        rows.append(dict(zip(headers, padded[: len(headers)])))
    return headers, rows


def validate_csv_structure(file_bytes):
    headers, rows = read_csv_headers_and_rows(file_bytes)
    required = [normalize_header(c) for c in WASTE_RECORD_CSV_COLUMNS]
    missing = [col for col in required if col not in headers]
    if missing:
        col_map = {normalize_header(c): c for c in WASTE_RECORD_CSV_COLUMNS}
        display_missing = [col_map.get(m, m) for m in missing]
        return {
            'valid': False,
            'missing_columns': display_missing,
            'row_count': len(rows),
            'headers_found': headers,
        }
    return {
        'valid': True,
        'missing_columns': [],
        'row_count': len(rows),
        'headers_found': headers,
    }


def build_waste_record_template_dataset():
    dataset = tablib.Dataset(headers=WASTE_RECORD_CSV_COLUMNS)
    return dataset


def _parse_bool(value):
    if value is None or str(value).strip() == '':
        return False
    return str(value).strip().lower() in ('1', 'true', 'yes', 'y')


def _parse_decimal(value):
    if value is None or str(value).strip() == '':
        return None
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None


def _parse_dt(value):
    if not value or not str(value).strip():
        return None
    s = str(value).strip()
    dt = parse_datetime(s)
    if dt:
        return dt
    d = parse_date(s)
    if d:
        return datetime.combine(d, datetime.min.time())
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def _lookup_waste_type(value):
    v = (value or '').strip()
    if not v:
        return None
    obj = WasteType.objects.filter(code__iexact=v).first()
    if obj:
        return obj
    return WasteType.objects.filter(name__iexact=v).first()


def _lookup_province(value):
    v = (value or '').strip()
    if not v:
        return None
    obj = Province.objects.filter(code__iexact=v).first()
    if obj:
        return obj
    return Province.objects.filter(name__iexact=v).first()


def _lookup_municipality(value, province):
    v = (value or '').strip()
    if not v or not province:
        return None
    qs = Municipality.objects.filter(province=province)
    obj = qs.filter(code__iexact=v).first()
    if obj:
        return obj
    return qs.filter(name__iexact=v).first()


def _lookup_ward(value, municipality):
    v = (value or '').strip()
    if not v or not municipality:
        return None
    qs = Ward.objects.filter(municipality=municipality)
    obj = qs.filter(code__iexact=v).first()
    if obj:
        return obj
    return qs.filter(name__iexact=v).first()


def _lookup_disposal_site(value, province):
    v = (value or '').strip()
    if not v:
        return None
    qs = DisposalSite.objects.all()
    if province:
        qs = qs.filter(province=province)
    return qs.filter(name__iexact=v).first()


def _lookup_user(value):
    v = (value or '').strip()
    if not v:
        return None
    return User.objects.filter(username__iexact=v).first()


def _row_get(row, key):
    return (row.get(normalize_header(key)) or '').strip()


def _build_reference_index(rows):
    ref_counts = {}
    for row in rows:
        ref = _row_get(row, 'reference_number')
        if ref:
            ref_counts[ref] = ref_counts.get(ref, 0) + 1
    refs_in_file = [r for r in ref_counts if ref_counts[r] >= 1]
    existing_refs = set(
        WasteRecord.objects.filter(reference_number__in=refs_in_file).values_list(
            'reference_number', flat=True,
        ),
    )
    return ref_counts, existing_refs


def _analyze_row(row, row_number, ref_counts, existing_refs, seen_refs):
    issues = []
    ref = _row_get(row, 'reference_number')
    waste_type_val = _row_get(row, 'waste_type')
    province_val = _row_get(row, 'province')
    municipality_val = _row_get(row, 'municipality')
    ward_val = _row_get(row, 'ward')
    disposal_method = _row_get(row, 'disposal_method')
    collection_date_raw = _row_get(row, 'collection_date')
    quantity = _parse_decimal(_row_get(row, 'quantity'))

    if not ref:
        issues.append({
            'code': 'missing_reference',
            'severity': 'warning',
            'message': 'No reference_number; a new reference will be auto-generated on import.',
        })
    elif ref_counts.get(ref, 0) > 1:
        if ref in seen_refs:
            issues.append({
                'code': 'duplicate_in_file',
                'severity': 'error',
                'message': f'Duplicate reference_number "{ref}" in CSV (will be skipped).',
            })
        seen_refs.add(ref)
    if ref and ref in existing_refs:
        issues.append({
            'code': 'exists_in_database',
            'severity': 'info',
            'message': f'Reference "{ref}" exists; row will update the existing record.',
        })

    if not waste_type_val:
        issues.append({'code': 'missing_waste_type', 'severity': 'error', 'message': 'waste_type is required.'})
    elif not _lookup_waste_type(waste_type_val):
        issues.append({
            'code': 'unknown_waste_type',
            'severity': 'error',
            'message': f'Unknown waste_type: {waste_type_val}',
        })

    if not province_val:
        issues.append({'code': 'missing_province', 'severity': 'error', 'message': 'province is required.'})
    else:
        province = _lookup_province(province_val)
        if not province:
            issues.append({
                'code': 'unknown_province',
                'severity': 'error',
                'message': f'Unknown province: {province_val}',
            })
        else:
            if municipality_val:
                municipality = _lookup_municipality(municipality_val, province)
                if not municipality:
                    issues.append({
                        'code': 'unknown_municipality',
                        'severity': 'error',
                        'message': f'Municipality "{municipality_val}" not found in {province_val}.',
                    })
                elif ward_val:
                    ward = _lookup_ward(ward_val, municipality)
                    if not ward:
                        issues.append({
                            'code': 'unknown_ward',
                            'severity': 'error',
                            'message': f'Ward "{ward_val}" not found in municipality "{municipality_val}".',
                        })
            elif ward_val:
                issues.append({
                    'code': 'ward_without_municipality',
                    'severity': 'warning',
                    'message': 'ward provided without municipality; ward cannot be resolved.',
                })

    if disposal_method and disposal_method not in VALID_DISPOSAL_METHODS:
        issues.append({
            'code': 'invalid_disposal_method',
            'severity': 'error',
            'message': f'Invalid disposal_method "{disposal_method}".',
        })

    if not collection_date_raw:
        issues.append({
            'code': 'missing_collection_date',
            'severity': 'error',
            'message': 'collection_date is required.',
        })
    else:
        collection_date = parse_date(collection_date_raw)
        if not collection_date:
            issues.append({
                'code': 'invalid_collection_date',
                'severity': 'error',
                'message': f'Invalid collection_date: {collection_date_raw}',
            })
        elif collection_date > timezone.now().date():
            issues.append({
                'code': 'future_collection_date',
                'severity': 'warning',
                'message': 'collection_date is in the future.',
            })

    if quantity is None:
        issues.append({
            'code': 'invalid_quantity',
            'severity': 'error',
            'message': 'quantity is missing or invalid.',
        })
    elif quantity <= 0:
        issues.append({
            'code': 'suspicious_quantity',
            'severity': 'warning',
            'message': 'quantity is zero or negative.',
        })

    if not _row_get(row, 'waste_source'):
        issues.append({
            'code': 'incomplete_record',
            'severity': 'warning',
            'message': 'waste_source is empty.',
        })
    if not _row_get(row, 'collection_location'):
        issues.append({
            'code': 'incomplete_record',
            'severity': 'warning',
            'message': 'collection_location is empty.',
        })

    disposal_site_val = _row_get(row, 'disposal_site')
    if disposal_site_val:
        province = _lookup_province(province_val) if province_val else None
        if province and not _lookup_disposal_site(disposal_site_val, province):
            issues.append({
                'code': 'unknown_disposal_site',
                'severity': 'warning',
                'message': f'Disposal site "{disposal_site_val}" not found for province.',
            })

    recorded_by_val = _row_get(row, 'recorded_by')
    if recorded_by_val and not _lookup_user(recorded_by_val):
        issues.append({
            'code': 'unknown_recorded_by',
            'severity': 'warning',
            'message': f'User "{recorded_by_val}" not found.',
        })

    has_errors = any(i['severity'] == 'error' for i in issues)
    has_warnings = any(i['severity'] in ('warning', 'info') for i in issues)
    is_suspicious = any(
        i['code'] in (
            'future_collection_date', 'suspicious_quantity', 'incomplete_record',
            'unknown_disposal_site', 'unknown_recorded_by', 'ward_without_municipality',
        )
        for i in issues
    )

    action = 'skip' if any(i['code'] == 'duplicate_in_file' for i in issues) else (
        'update' if ref and ref in existing_refs else 'insert'
    )

    return {
        'row_number': row_number,
        'data': {col: _row_get(row, col) for col in DISPLAY_COLUMNS},
        'action': action,
        'issues': issues,
        'has_errors': has_errors,
        'has_warnings': has_warnings,
        'is_suspicious': is_suspicious,
    }


def build_review_summary(preview_rows):
    return {
        'total_rows': len(preview_rows),
        'insert_count': sum(1 for r in preview_rows if r['action'] == 'insert'),
        'update_count': sum(1 for r in preview_rows if r['action'] == 'update'),
        'skip_count': sum(1 for r in preview_rows if r['action'] == 'skip'),
        'duplicate_references_in_file': sum(
            1 for r in preview_rows
            if any(i['code'] == 'duplicate_in_file' for i in r['issues'])
        ),
        'rows_with_errors': sum(1 for r in preview_rows if r['has_errors']),
        'rows_with_warnings': sum(1 for r in preview_rows if r['has_warnings']),
        'suspicious_count': sum(1 for r in preview_rows if r['is_suspicious']),
        'can_approve': not any(
            r['has_errors'] and r['action'] != 'skip' for r in preview_rows
        ),
    }


def preview_waste_records(file_bytes, page=1, page_size=50):
    """Step 4–5: preview rows and automated review checks."""
    structure = validate_csv_structure(file_bytes)
    if not structure['valid']:
        return {
            'valid': False,
            'missing_columns': structure['missing_columns'],
            'summary': {},
            'rows': [],
        }

    _, rows = read_csv_headers_and_rows(file_bytes)
    ref_counts, existing_refs = _build_reference_index(rows)
    seen_refs = set()
    preview_rows = []
    for idx, row in enumerate(rows, start=2):
        preview_rows.append(
            _analyze_row(row, idx, ref_counts, existing_refs, seen_refs),
        )

    summary = build_review_summary(preview_rows)
    total = len(preview_rows)
    page_size = max(1, min(page_size, 200))
    total_pages = max(1, (total + page_size - 1) // page_size)
    page = max(1, min(page, total_pages))
    start = (page - 1) * page_size
    end = start + page_size

    return {
        'valid': True,
        'summary': summary,
        'rows': preview_rows[start:end],
        'page': page,
        'page_size': page_size,
        'total_rows': total,
        'total_pages': total_pages,
    }


def execute_waste_record_import(file_bytes):
    """Step 7: import/update by reference_number after approval."""
    _, rows = read_csv_headers_and_rows(file_bytes)
    ref_counts, _ = _build_reference_index(rows)
    seen_refs = set()
    totals = {
        'imported': 0,
        'updated': 0,
        'skipped': 0,
        'failed': 0,
        'new': 0,
        'update': 0,
        'error': 0,
        'skip': 0,
    }
    errors = []

    for idx, row in enumerate(rows, start=2):
        ref = _row_get(row, 'reference_number')
        if ref and ref_counts.get(ref, 0) > 1:
            if ref in seen_refs:
                totals['skipped'] += 1
                totals['skip'] += 1
                errors.append({
                    'row': idx,
                    'errors': [f'Skipped duplicate reference_number "{ref}".'],
                })
                continue
            seen_refs.add(ref)

        preview = _analyze_row(row, idx, ref_counts, existing_refs, seen_refs)
        if preview['has_errors']:
            totals['failed'] += 1
            totals['error'] += 1
            errors.append({
                'row': idx,
                'errors': [i['message'] for i in preview['issues'] if i['severity'] == 'error'],
            })
            continue

        try:
            with transaction.atomic():
                result = _import_single_row(row)
            if result == 'new':
                totals['imported'] += 1
                totals['new'] += 1
            elif result == 'update':
                totals['updated'] += 1
                totals['update'] += 1
            elif result == 'skip':
                totals['skipped'] += 1
                totals['skip'] += 1
        except Exception as exc:
            totals['failed'] += 1
            totals['error'] += 1
            errors.append({'row': idx, 'errors': [str(exc)]})

    return {'totals': totals, 'errors': errors}


def _import_single_row(row):
    ref = _row_get(row, 'reference_number')
    instance = None
    if ref:
        instance = WasteRecord.objects.filter(reference_number=ref).first()

    waste_type = _lookup_waste_type(_row_get(row, 'waste_type'))
    if not waste_type:
        raise ValueError(f'Unknown waste_type: {_row_get(row, "waste_type")}')

    province = _lookup_province(_row_get(row, 'province'))
    if not province:
        raise ValueError(f'Unknown province: {_row_get(row, "province")}')

    quantity = _parse_decimal(_row_get(row, 'quantity'))
    if quantity is None:
        raise ValueError('Invalid or missing quantity')

    collection_date = parse_date(_row_get(row, 'collection_date'))
    if not collection_date:
        raise ValueError('Invalid or missing collection_date')

    municipality = _lookup_municipality(_row_get(row, 'municipality'), province)
    ward = _lookup_ward(_row_get(row, 'ward'), municipality)
    disposal_site = _lookup_disposal_site(_row_get(row, 'disposal_site'), province)
    recorded_by = _lookup_user(_row_get(row, 'recorded_by'))

    is_new = instance is None
    if is_new:
        instance = WasteRecord()

    instance.waste_type = waste_type
    instance.quantity = quantity
    instance.unit = _row_get(row, 'unit') or 'tonnes'
    instance.waste_source = _row_get(row, 'waste_source') or '—'
    instance.disposal_method = _row_get(row, 'disposal_method') or WasteRecord.DisposalMethod.OTHER
    instance.collection_location = _row_get(row, 'collection_location') or '—'
    instance.collection_date = collection_date
    instance.province = province
    instance.municipality = municipality
    instance.ward = ward
    instance.disposal_site = disposal_site
    instance.recorded_by = recorded_by
    instance.notes = _row_get(row, 'notes')

    if ref:
        instance.reference_number = ref

    instance.is_deleted = _parse_bool(_row_get(row, 'is_deleted'))
    deleted_at = _parse_dt(_row_get(row, 'deleted_at'))
    instance.deleted_at = deleted_at if instance.is_deleted else None

    created_at = _parse_dt(_row_get(row, 'created_at'))
    updated_at = _parse_dt(_row_get(row, 'updated_at'))

    instance.save()

    if created_at and is_new:
        WasteRecord.objects.filter(pk=instance.pk).update(created_at=created_at)
    if updated_at:
        WasteRecord.objects.filter(pk=instance.pk).update(updated_at=updated_at)

    return 'new' if is_new else 'update'
