from django.db.models import ProtectedError
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Supplier
from core.models import Country, Currency, Status
from .forms import SupplierForm, CsvUploadForm
from django.core.paginator import Paginator
from django.http import HttpResponse
import csv
import re
import io
from django.db import models
from users.models import UserRole
from django.contrib import messages

# Create your views here.
@login_required
def suppliers_list(request):

    max_permission = UserRole.objects.filter(user_id=request.user).aggregate(max_permission=models.Max('role__suppliers'))['max_permission'] or 0

    if max_permission == 0:
        return redirect('dashboard')
    
    suppliers_list = Supplier.objects.all().order_by('id_supplier')

    id_supplier = request.GET.get('id_supplier')
    name = request.GET.get('name')
    country = request.GET.get('country')
    status = request.GET.get('status')

    if id_supplier:
        suppliers_list = suppliers_list.filter(id_supplier__icontains=id_supplier)
    if name:
        suppliers_list = suppliers_list.filter(name__icontains=name)
    if country:
        suppliers_list = suppliers_list.filter(country__name__icontains=country)
    if status is not None and status != '':
        suppliers_list = suppliers_list.filter(status=status)

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="suppliers.csv"'

        response.write('\ufeff'.encode('utf-8'))
        writer = csv.writer(response)

        writer.writerow(['ID proveedor', 'Razón social', 'Nombre', 'NIT', 'País', 'Departamento', 'Ciudad', 'Dirección', 'Código postal', 'Teléfono', 'Correo', 'Nombre de contacto', 'Cargo del contacto',
                  'Categoría', 'Plazo de pago', 'Moneda', 'Medio de pago', 'Cuenta bancaria', 'Estado', 'Creado por', 'Creado el', 'Actualizado el'])

        for supplier in suppliers_list:
            writer.writerow([
                supplier.id_supplier,
                supplier.legal_name,
                supplier.name,
                supplier.tax_id,
                supplier.country,
                supplier.state_province,
                supplier.city,
                supplier.address,
                supplier.zip_code,
                supplier.phone,
                supplier.email,
                supplier.contact_name,
                supplier.contact_role,
                supplier.category,
                supplier.payment_terms,
                supplier.currency,
                supplier.payment_method,
                supplier.bank_account,
                supplier.status,
                supplier.created_by.username if supplier.created_by else 'N/A',
                supplier.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                supplier.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
            ])
        return response

    paginator = Paginator(suppliers_list,10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    try:
        all_statuses = Status.objects.all().order_by('name')
    except NameError:
        all_statuses = []

    try:
        all_countries = Country.objects.all().order_by('name')
    except NameError:
        all_countries = []

    context = {
            'page_obj': page_obj,
            'all_statuses': all_statuses,
            'all countries': all_countries,
        }

    return render(request, 'suppliers/supplier_list.html', context)

@login_required
def supplier_create(request):

    max_permission = UserRole.objects.filter(user_id=request.user).aggregate(max_permission=models.Max('role__suppliers'))['max_permission'] or 0

    if max_permission == 1:
        return redirect('suppliers:suppliers_list')
    if max_permission == 0:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():

            supplier = form.save(commit=False)
            supplier.created_by = request.user
            supplier.save()
            messages.success(request, f"Proveedor {supplier} creado correctamente.")
            return redirect('suppliers:suppliers_list')
    else:
        form = SupplierForm()

    return render(request, 'suppliers/supplier_form.html',{'form':form})

@login_required
def supplier_edit(request,pk):

    supplier = get_object_or_404(Supplier,pk=pk)

    max_permission = UserRole.objects.filter(user_id=request.user).aggregate(max_permission=models.Max('role__suppliers'))['max_permission'] or 0

    if max_permission == 1:
        return redirect('suppliers:suppliers_list')
    if max_permission == 0:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            messages.success(request, f"Proveedor {supplier} actualizado correctamente.")
            return redirect('suppliers:suppliers_list')
    else:
        form = SupplierForm(instance=supplier)

    context = {
        'form': form,
        'supplier': supplier,
    }

    return render(request, 'suppliers/supplier_form.html', context)

@login_required
def supplier_delete(request,pk):

    max_permission = UserRole.objects.filter(user_id=request.user).aggregate(max_permission=models.Max('role__suppliers'))['max_permission'] or 0

    if max_permission < 2:
        return redirect('suppliers:suppliers_list')
    
    supplier = get_object_or_404(Supplier,pk=pk)

    if request.method == 'POST':
        try:
            supplier.delete()
            messages.success(request, f"Proveedor {supplier} eliminado.")
        except ProtectedError:
            messages.error(
                request,
                f"No se puede eliminar {supplier} porque ya se usa en otros registros "
                f"(compras, ventas o movimientos). Puede marcarlo como inactivo."
            )
        return redirect('suppliers:suppliers_list')
    
    return redirect('suppliers:suppliers_list')

@login_required
def supplier_bulk_create(request):

    max_permission = UserRole.objects.filter(user_id=request.user).aggregate(max_permission=models.Max('role__suppliers'))['max_permission'] or 0

    if max_permission < 2:
        return redirect('suppliers:suppliers_list')
    
    if request.method == 'POST':
        form = CsvUploadForm(request.POST,request.FILES)

        if form.is_valid():
            csv_file = request.FILES['csv_file']

            try:
                data_set = csv_file.read().decode('UTF-8')
            except UnicodeDecodeError:
                try:
                    csv_file.seek(0)
                    data_set = csv_file.read().decode('ISO-8859-1')
                except Exception as e:
                    return render(request, 'suppliers/supplier_bulk_upload.html',{'form':form})
                
            io_string = io.StringIO(data_set)
            reader = csv.DictReader(io_string)

            if reader.fieldnames:
                if reader.fieldnames[0].startswith('\ufeff'):
                    reader.fieldnames[0] = reader.fieldnames[0].lstrip('/ufeff')

                cleaned_fieldnames = [key.strip().lower() for key in reader.fieldnames]
                reader.fieldnames = cleaned_fieldnames

            successful_records = []
            error_records = []
            suppliers_to_create = []

            for i, row in enumerate(reader):

                row_number = i + 2
                form_data = {}

                for key,value in row.items():
                    cleaned_value = value.strip() if isinstance(value,str) else value
                    form_data[key] = cleaned_value

                form = SupplierForm(form_data)

                if form.is_valid():
                    supplier = form.save(commit=False)
                    supplier.created_by = request.user
                    suppliers_to_create.append(supplier)
                    successful_records.append({'row':row_number, 'data':form_data})
                else:
                    errors = {
                        field:', '.join(err)
                        for field, err in form.errors.items()
                    }
                    error_records.append({
                        'row': row_number,
                        'data': form_data,
                        'errors': errors
                    })
            
            if suppliers_to_create:
                Supplier.objects.bulk_create(suppliers_to_create)

            messages.success(request, f'Proceso terminado. Se crearon {len(successful_records)} proveedores.')

            context = {
                'form': form,
                'successful_count': len(successful_records),
                'error_count': len(error_records),
                'total_rows': len(successful_records) + len(error_records),
                'error_records': error_records,
                'successful_records': successful_records,
                'report_generated': True
            }

            return render(request, 'suppliers/supplier_bulk_upload.html', context)
        
        return render(request, 'suppliers/supplier_bulk_upload.html', {'form':form})
    
    else:

        form = CsvUploadForm()
        return render(request, 'suppliers/supplier_bulk_upload.html', {'form':form})
    

@login_required
def download_template_suppliers(request):

    header_fields = ['id_supplier', 'legal_name', 'name', 'tax_id', 'country', 'state_province', 'city', 'address', 'zip_code', 'phone', 'email', 'contact_name', 'contact_role',
                  'category', 'payment_terms', 'currency', 'payment_method', 'bank_account', 'status']
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="supplier_template.csv"'

    writer = csv.writer(response)
    writer.writerow(header_fields)

    return response