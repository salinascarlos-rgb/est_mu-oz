from datetime import date

from django.test import TestCase
from django.urls import reverse

from core.models import Country, Currency
from core.testing import create_users
from purchases.models import OrderStatus, PurchaseOrder
from .models import Supplier

BASE = dict(legal_name='Proveedor SAS', name='Proveedor', tax_id='900', state_province='Valle', city='Yumbo',
            address='Calle 1', zip_code=760001, phone=3001234567, email='p@x.co', contact_name='Ana',
            contact_role='Ventas', category='Materias primas', payment_terms='30 días',
            payment_method='Transferencia', bank_account='123', status='Active')


class SupplierViewsTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin, cls.viewer = create_users()
        cls.country = Country.objects.get(name='Colombia')
        cls.cop = Currency.objects.get(symbol='COP')
        cls.supplier = Supplier.objects.create(id_supplier='P001', country=cls.country, currency=cls.cop, **BASE)

    def setUp(self):
        self.client.force_login(self.admin)

    def data(self, **extra):
        data = dict(BASE, id_supplier='P002', country=self.country.pk, currency=self.cop.pk)
        data.update(extra)
        return data

    def test_list_csv_has_ordered_columns(self):
        self.assertContains(self.client.get(reverse('suppliers:suppliers_list')), 'Proveedor')
        lines = self.client.get(reverse('suppliers:suppliers_list'), {'export': 'csv'}).content.decode('utf-8-sig').splitlines()
        self.assertTrue(lines[0].startswith('ID proveedor,Razón social,Nombre,NIT'))
        self.assertTrue(lines[1].startswith('P001,'))

    def test_create_edit_and_status(self):
        r = self.client.post(reverse('suppliers:supplier_create'), self.data(), follow=True)
        self.assertRedirects(r, reverse('suppliers:suppliers_list'))
        self.assertContains(r, 'creado correctamente')
        r = self.client.post(reverse('suppliers:supplier_edit', args=[self.supplier.pk]),
                             self.data(id_supplier='P001', status='Inactive'))
        self.assertRedirects(r, reverse('suppliers:suppliers_list'))
        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.status, 'Inactive')

    def test_status_option_is_selected_when_editing(self):
        r = self.client.get(reverse('suppliers:supplier_edit', args=[self.supplier.pk]))
        self.assertContains(r, '<option value="Active" selected>', html=False)

    def test_delete_supplier_with_orders_shows_message(self):
        PurchaseOrder.objects.create(id_purchase_order='1', id_supplier=self.supplier, estimated_delivery_date=date.today(),
                                     status=OrderStatus.objects.get(symbol='CONFIRMED'), created_by=self.admin)
        r = self.client.post(reverse('suppliers:supplier_delete', args=[self.supplier.pk]), follow=True)
        self.assertContains(r, 'No se puede eliminar')
        self.assertTrue(Supplier.objects.filter(pk=self.supplier.pk).exists())

    def test_delete_unused(self):
        s = Supplier.objects.create(id_supplier='P009', **BASE)
        self.client.post(reverse('suppliers:supplier_delete', args=[s.pk]))
        self.assertFalse(Supplier.objects.filter(pk=s.pk).exists())

    def test_view_only_user(self):
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.get(reverse('suppliers:suppliers_list')).status_code, 200)
        for name, args in [('suppliers:supplier_create', []), ('suppliers:supplier_edit', [self.supplier.pk]),
                           ('suppliers:supplier_bulk_create', [])]:
            self.assertRedirects(self.client.get(reverse(name, args=args)), reverse('suppliers:suppliers_list'))
