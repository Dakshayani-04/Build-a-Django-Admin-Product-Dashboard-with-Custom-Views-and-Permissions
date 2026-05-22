import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model
from inventory.models import Product, StockAudit

User = get_user_model()

c = Client()
admin = User.objects.get(username='superuser')

c.force_login(admin)

r = c.get('/admin/inventory/product/')
html = r.content.decode()
has_low_span = ('Low Stock' in html and 'style="color: red"' in html)
print('LOW_SPAN', has_low_span)

p_with_audit = Product.objects.filter(audit_logs__isnull=False).first()
rc = c.get(f'/admin/inventory/product/{p_with_audit.id}/change/')
html2 = rc.content.decode()
print('HAS_ADD_ROW', 'add-row' in html2, 'HAS_DELETE', 'DELETE' in html2)

products = list(Product.objects.all()[:2])
ids = [str(p.id) for p in products]
post_data = {'action': 'mark_clearance', 'select_across': '0', '_selected_action': ids}
rc2 = c.post('/admin/inventory/product/', post_data, follow=True)
print('ACTION_STATUS', rc2.status_code)

for p in products:
    p.refresh_from_db()
    audits = StockAudit.objects.filter(product=p, reason__icontains='Price marked for clearance')
    print('PRODUCT', p.id, p.price, 'AUDITS', audits.count(), audits.first().performed_by.username if audits.exists() else None)
