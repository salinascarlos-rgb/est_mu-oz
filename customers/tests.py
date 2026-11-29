from datetime import date

from django.test import TestCase
from django.urls import reverse

from core.testing import create_users
from sales.models import SalesOrder, SalesOrderStatus
from .models import Customer

BASE = dict(legal_name='Ferretería SAS', name='Ferretería', tax_id='900', state_province='Valle', city='Yumbo',
            address='Calle 1', zip_code=760001, phone=3001234567, email='p@x.co', contact_name='Ana',
            contact_role='Ventas', category='Materias primas', payment_terms='30 días',
            payment_method='Transferencia', bank_account='123', status='Active')


class CustomerViewsTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin, cls.viewer = create_users()
        cls.customer = Customer.objects.create(id_customer='C001', country='Colombia', currency='COP', **BASE)

    def setUp(self):
        self.client.force_login(self.admin)

    def data(self, **extra):
        data = dict(BASE, id_customer='C002', country='Colombia', currency='COP')
        data.update(extra)
        return data

    def test_list_csv_has_ordered_columns(self):
        self.assertContains(self.client.get(reverse('customers:customers_list')), 'Ferretería')
        lines = self.client.get(reverse('customers:customers_list'), {'export': 'csv'}).content.decode('utf-8-sig').splitlines()
        self.assertTrue(lines[0].startswith('ID cliente,Razón social,Nombre,NIT'))
        self.assertTrue(lines[1].startswith('C001,'))

    def test_create_edit_and_status(self):
        r = self.client.post(reverse('customers:customer_create'), self.data(), follow=True)
        self.assertRedirects(r, reverse('customers:customers_list'))
        self.assertContains(r, 'creado correctamente')
        r = self.client.post(reverse('customers:customer_edit', args=[self.customer.pk]),
                             self.data(id_customer='C001', status='Inactive'))
        self.assertRedirects(r, reverse('customers:customers_list'))
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.status, 'Inactive')

    def test_status_option_is_selected_when_editing(self):
        r = self.client.get(reverse('customers:customer_edit', args=[self.customer.pk]))
        self.assertContains(r, '<option value="Active" selected>', html=False)

    def test_delete_customer_with_orders_shows_message(self):
        SalesOrder.objects.create(id_sales_order='SO-00001', id_customer=self.customer, estimated_delivery_date=date.today(),
                                  status=SalesOrderStatus.objects.get(symbol='CONFIRMED'), created_by=self.admin)
        r = self.client.post(reverse('customers:customer_delete', args=[self.customer.pk]), follow=True)
        self.assertContains(r, 'No se puede eliminar')
        self.assertTrue(Customer.objects.filter(pk=self.customer.pk).exists())

    def test_delete_unused(self):
        c = Customer.objects.create(id_customer='C009', **BASE)
        self.client.post(reverse('customers:customer_delete', args=[c.pk]))
        self.assertFalse(Customer.objects.filter(pk=c.pk).exists())

    def test_view_only_user(self):
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.get(reverse('customers:customers_list')).status_code, 200)
        for name, args in [('customers:customer_create', []), ('customers:customer_edit', [self.customer.pk]),
                           ('customers:customer_bulk_create', [])]:
            self.assertRedirects(self.client.get(reverse(name, args=args)), reverse('customers:customers_list'))
