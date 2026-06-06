"""Standard waste type catalog for seeding and UI templates."""

WASTE_TYPE_CATALOG = [
    {'name': 'Plastic Bottles', 'code': 'WT001', 'category': 'Recyclable Waste'},
    {'name': 'Food Waste', 'code': 'WT002', 'category': 'Organic Waste'},
    {'name': 'Used Batteries', 'code': 'WT003', 'category': 'Hazardous Waste'},
    {'name': 'Waste Oil', 'code': 'WT004', 'category': 'Hazardous Waste'},
    {'name': 'Scrap Metal', 'code': 'WT005', 'category': 'Recyclable Waste'},
    {'name': 'Cardboard', 'code': 'WT006', 'category': 'Recyclable Waste'},
    {'name': 'Medical Sharps', 'code': 'WT007', 'category': 'Healthcare Waste'},
    {'name': 'Coconut Husk', 'code': 'WT008', 'category': 'Agricultural Waste'},
    {'name': 'Fishing Nets', 'code': 'WT009', 'category': 'Marine Waste'},
    {'name': 'Construction Rubble', 'code': 'WT010', 'category': 'Construction & Demolition Waste'},
]

WASTE_CATEGORIES = [
    'Recyclable Waste',
    'Organic Waste',
    'Hazardous Waste',
    'Healthcare Waste',
    'Agricultural Waste',
    'Marine Waste',
    'Construction & Demolition Waste',
]

HAZARDOUS_CATEGORIES = {'Hazardous Waste', 'Healthcare Waste'}
