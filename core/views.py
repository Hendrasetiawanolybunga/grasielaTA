from django.db.models import Sum, Q
from django.db.models.functions import TruncMonth 
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from datetime import datetime, timedelta
from calendar import month_abbr 

# --- Import untuk Laporan PDF menggunakan ReportLab ---
from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import A4
# ----------------------------------------------------

# Import Models
from .models import Pelanggan, Barang, Penyewaan, DetailSewa

# Import Tools untuk Laporan
from django_tables2 import SingleTableView
from django_filters.views import FilterView 
from django_tables2.rows import BoundRow 

# Import Table dan Filter yang sudah Anda buat (Diasumsikan ada di core/tables.py dan core/filters.py)
from .tables import PenyewaanReportTable, KeuanganReportTable, DetailBarangReportTable, PelangganReportTable
from .filters import PenyewaanFilter, KeuanganFilter, DetailBarangFilter


# =================================================================
# FUNGSI CONTEXT DASHBOARD ADMIN
# =================================================================
def admin_dashboard_context(request):
    """
    Mengambil data agregasi untuk ditampilkan di dashboard Admin.
    Diperbarui untuk menampilkan data 6 bulan terakhir secara konsisten.
    """
    
    # --- 1. Data Cards ---
    total_pelanggan = Pelanggan.objects.count()
    total_barang = Barang.objects.count()
    
    # Total Penyewaan yang sukses (Confirmed/Completed)
    penyewaan_sukses = Penyewaan.objects.filter(
        statusSewa__in=['Confirmed', 'Completed']
    )
    total_penyewaan = penyewaan_sukses.count()
    
    # Total Pendapatan
    total_pendapatan_agg = penyewaan_sukses.aggregate(Sum('totalBayar'))
    total_pendapatan = total_pendapatan_agg.get('totalBayar__sum', 0.00) or 0.00
    
    
    # --- 2. Data Grafik (Pendapatan 6 Bulan Terakhir) ---
    
    today = datetime.now()
    
    # 2.1. Tentukan Tanggal Mulai (6 bulan terakhir termasuk bulan ini)
    # Dapatkan bulan saat ini (hanya tahun dan bulan)
    current_month_start = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    # Mundur 5 bulan untuk mendapatkan awal periode (6 bulan termasuk bulan ini)
    five_months_ago = current_month_start
    for i in range(5):
        # Cari hari pertama bulan sebelumnya
        if five_months_ago.month == 1:
            five_months_ago = five_months_ago.replace(year=five_months_ago.year - 1, month=12)
        else:
            five_months_ago = five_months_ago.replace(month=five_months_ago.month - 1)
    
    # print(f"Current month start: {current_month_start}")
    # print(f"Five months ago (start of range): {five_months_ago}")
    
    # Gunakan five_months_ago sebagai awal periode
    start_of_range = five_months_ago
        
    
    # 2.2. Ambil data aktual dari database
    # print(f"Filtering rentals from date: {start_of_range}")
    filtered_rentals = penyewaan_sukses.filter(tanggalPesan__gte=start_of_range)
    # print(f"Found {filtered_rentals.count()} rentals in the date range")
    
    # Print some sample rental data for debugging
    # sample_rentals = filtered_rentals[:5]
    # for rental in sample_rentals:
    #     print(f"Rental ID: {rental.idPenyewaan}, Date: {rental.tanggalPesan}, Status: {rental.statusSewa}, Total: {rental.totalBayar}")
    
    pendapatan_per_bulan_qs = filtered_rentals.annotate(
        month=TruncMonth('tanggalPesan')
    ).values('month').annotate(
        total=Sum('totalBayar')
    ).order_by('month')
    
    # print(f"Aggregation query returned {pendapatan_per_bulan_qs.count()} grouped records")
    # for item in pendapatan_per_bulan_qs:
    #     print(f"  Month: {item['month']} (type: {type(item['month'])}), Total: {item['total']}")
    
    # Improved data processing to ensure correct data types
    pendapatan_dict = {}
    for p in pendapatan_per_bulan_qs:
        month_value = p['month']
        total_value = p['total']
        
        # Convert month to date if it's datetime
        if isinstance(month_value, datetime):
            key = month_value.date()
        else:
            key = month_value
            
        # print(f"Processing month_value: {month_value} (type: {type(month_value)}), converted key: {key} (type: {type(key)})")
            
        # Ensure total value is converted to float correctly
        if total_value is not None:
            pendapatan_dict[key] = float(total_value)
        else:
            pendapatan_dict[key] = 0.0
            
        # print(f"Aggregated data - Month: {key}, Revenue: {pendapatan_dict[key]}")

    
    # 2.3. Generate 6 bulan lengkap (dari 6 bulan lalu hingga bulan ini)
    bulan_label = []
    pendapatan_bulanan = []
    
    # Mulai dari bulan ke-5 yang lalu (awal periode)
    current_date = start_of_range 
    
    # print(f"Generating data for 6 months starting from: {start_of_range}")
    # print(f"Keys in pendapatan_dict: {list(pendapatan_dict.keys())}")
    
    # Kita iterasi sebanyak 6 bulan
    for i in range(6):
        
        # Format label: Singkatan Bulan Tahun (e.g., Jun 2025)
        label = current_date.strftime('%b %Y') 
        bulan_label.append(label)
        
        # Key pencarian harus dalam format datetime.date
        data_key = current_date.date() 
        
        # Debug the key matching
        # print(f"Checking month {i+1}: {data_key} (looking for this key in dict)")
        # print(f"Available keys: {list(pendapatan_dict.keys())}")
        
        # Try to find matching key (handle potential type mismatches)
        pendapatan = 0.0
        for dict_key, dict_value in pendapatan_dict.items():
            # Compare dates regardless of whether they're date or datetime objects
            if hasattr(dict_key, 'date') and dict_key.date() == data_key:
                pendapatan = dict_value
                break
            elif dict_key == data_key:
                pendapatan = dict_value
                break
                
        # print(f"  Found revenue: {pendapatan}")
        pendapatan_bulanan.append(pendapatan)
        
        # Maju ke bulan berikutnya dengan cara yang lebih robust
        if current_date.month == 12:
            current_date = current_date.replace(year=current_date.year + 1, month=1)
        else:
            current_date = current_date.replace(month=current_date.month + 1)
            
    # Ensure we always have 6 data points, even if no data exists
    if len(pendapatan_bulanan) == 0:
        pendapatan_bulanan = [0.0] * 6
            
    
    # Debug print for troubleshooting
    # print(f"Dashboard data - Total rentals: {total_penyewaan}, Total revenue: {total_pendapatan}")
    # print(f"Monthly labels: {bulan_label}")
    # print(f"Monthly revenue: {pendapatan_bulanan}")
    
    context = {
        'total_pelanggan': total_pelanggan,
        'total_barang': total_barang,
        'total_penyewaan': total_penyewaan,
        'total_pendapatan': total_pendapatan,
        'pendapatan_bulanan': pendapatan_bulanan,
        'bulan_label': bulan_label,
        'has_real_data': total_penyewaan > 0 or total_pendapatan > 0
    }
    
    return context


# =================================================================
# FUNGSI MIXIN DAN VIEW UNTUK LAPORAN (HTML/Filter View)
# =================================================================

class AdminReportMixin:
    """Mixin untuk mengatur template AdminLTE dan pembatasan akses."""
    template_name = 'admin/report_template.html'
    
    @classmethod
    def as_view(cls, **initkwargs):
        """Memastikan hanya staff/admin yang bisa mengakses laporan."""
        view = super().as_view(**initkwargs)
        return staff_member_required(view)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = self.report_title
        
        # 🔥 PENTING: Untuk mempertahankan sidebar, kita beri tahu Jazzmin aplikasi apa yang aktif.
        self.request.current_app = 'core'
        context['current_app'] = 'core'
        
        # Tambahkan filter ke context agar bisa digunakan di tombol PDF
        safe_params = {k: v for k, v in self.request.GET.items() if k not in ['page', 'sort']}
        context['current_filter_params'] = "&" + "&".join(f"{k}={v}" for k, v in safe_params.items())
        return context


# -----------------------------------------------------------------
# 1. Laporan Penyewaan (HTML View)
# -----------------------------------------------------------------
class PenyewaanReportView(AdminReportMixin, FilterView, SingleTableView):
    model = Penyewaan
    table_class = PenyewaanReportTable
    filterset_class = PenyewaanFilter
    report_title = "Laporan Data Penyewaan"
    
# -----------------------------------------------------------------
# 2. Laporan Keuangan (HTML View)
# -----------------------------------------------------------------
class KeuanganReportView(AdminReportMixin, FilterView, SingleTableView):
    model = Penyewaan
    table_class = KeuanganReportTable
    filterset_class = KeuanganFilter
    report_title = "Laporan Keuangan (Pendapatan)"

    def get_queryset(self):
        # Default Querset hanya Completed
        queryset = super().get_queryset().filter(statusSewa='Completed')
        return queryset.order_by('-tanggalPesan') # Pengurutan default

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        total_pendapatan_agg = self.object_list.aggregate(Sum('totalBayar'))
        total_pendapatan = total_pendapatan_agg.get('totalBayar__sum', 0.00) or 0.00
        context['total_pendapatan'] = total_pendapatan
        return context


# -----------------------------------------------------------------
# 3. Laporan Barang (Status Barang - HTML View)
# -----------------------------------------------------------------
class BarangReportView(AdminReportMixin, FilterView, SingleTableView):
    model = DetailSewa
    table_class = DetailBarangReportTable
    filterset_class = DetailBarangFilter
    report_title = "Laporan Status Barang Sewa"

    def get_queryset(self):
        return super().get_queryset().select_related('idPenyewaan', 'idBarang').order_by('idPenyewaan')

# -----------------------------------------------------------------
# 4. Laporan Data Pelanggan (HTML View)
# -----------------------------------------------------------------
class PelangganReportView(AdminReportMixin, SingleTableView):
    model = Pelanggan
    table_class = PelangganReportTable
    report_title = "Laporan Data Pelanggan"
    
    def get_queryset(self):
        # Get the base queryset
        queryset = super().get_queryset()
        
        # Check if there's a search parameter
        search_query = self.request.GET.get('search', '')
        if search_query:
            queryset = queryset.filter(
                Q(namaPelanggan__icontains=search_query) |
                Q(noHp__icontains=search_query)
            )        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add search query to context for the template
        context['search_query'] = self.request.GET.get('search', '')
        return context

# =================================================================
# FUNGSI PDF GENERATOR (REPORTLAB)
# =================================================================

def generate_reportlab_pdf(request, filterset_class, model_class, table_class, title, is_keuangan=False):
    """Fungsi pembantu untuk menghasilkan PDF menggunakan ReportLab dengan layout profesional."""
    
    # 1. Siapkan Response dan Document
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{title.replace(" ", "_")}.pdf"'

    # Set uniform margins to 1 inch (72 points) for standard reports
    margin = 72
    
    # Use reduced margins for landscape reports to maximize table space
    landscape_margin = 36  # 0.5 inch margins for landscape reports
    
    # Use LANDSCAPE orientation for rental and financial reports with dense data
    if model_class == Penyewaan or is_keuangan:
        from reportlab.lib.pagesizes import landscape
        doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=landscape_margin,
                                leftMargin=landscape_margin, topMargin=margin, bottomMargin=margin)
    else:
        doc = SimpleDocTemplate(response, pagesize=A4, rightMargin=margin,
                                leftMargin=margin, topMargin=margin, bottomMargin=margin)
    styles = getSampleStyleSheet()
    Story = []

    # 2. Ambil Data dan Filter
    queryset = model_class.objects.all()

    # Khusus untuk Keuangan, filter data sukses sejak awal
    if model_class == Penyewaan and is_keuangan:
        queryset = queryset.filter(statusSewa='Completed')

    # Inisialisasi FilterSet
    f = filterset_class(request.GET, queryset=queryset)

    # Dapatkan field pengurutan yang aman (safe ordering field)
    # Skip 'nomor' field as it's not a real database field
    ordering_field = None
    try:
        ordering_field = getattr(table_class.Meta, 'order_by', None)
        if ordering_field is None:
            # Find the first real database field (not 'nomor' or accessor fields)
            for field_name in table_class.Meta.fields:
                if field_name != 'nomor':
                    # Check if this is a real database field by checking model metadata
                    try:
                        # Try to get the field from the model
                        model_field = model_class._meta.get_field(field_name)
                        # If we get here, it's a real field
                        ordering_field = field_name
                        break
                    except:
                        # This might be an accessor field, skip it
                        continue
            # If no valid field found, fall back to primary key
            if ordering_field is None:
                ordering_field = 'pk'
    except (AttributeError, IndexError):
        ordering_field = 'pk'

    # Lakukan pengurutan dengan field yang aman
    if ordering_field and ordering_field != 'nomor':
        try:
            filtered_queryset = f.qs.order_by(ordering_field)
        except:
            # If ordering fails, fall back to no ordering
            filtered_queryset = f.qs.all()
    else:
        filtered_queryset = f.qs.all()

    # Import tambahan
    from reportlab.platypus import Image, PageBreak
    from reportlab.lib.units import inch
    from datetime import datetime
    import os
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Table, TableStyle, Paragraph, Spacer
    from reportlab.lib import colors
    from django.db.models import Sum
    from django_tables2.rows import BoundRow

    # 3. Header Section with Logo and Company Information in a single horizontal line
    logo_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'static', 'img', 'about', 'logo.jpeg'
    )
    logo_exists = os.path.exists(logo_path)
    
    # Define styles for header elements
    company_name_style = ParagraphStyle(
        'CompanyNameStyle',
        parent=styles['Title'],
        fontSize=18,  # Business name font size (18pt Bold)
        fontName='Helvetica-Bold',
        alignment=0,  # Left align for better positioning in table
        spaceAfter=6
    )
    
    company_info_style = ParagraphStyle(
        'CompanyInfoStyle',
        parent=styles['Normal'],
        fontSize=10,  # Address and phone font size (10pt)
        alignment=0,  # Left align for better positioning in table
        spaceAfter=2
    )
    
    # Create a table with 2 columns for logo and company info
    if logo_exists:
        try:
            # Create logo with 65px size
            logo = Image(logo_path, width=65, height=65)
            # Create company info paragraph
            company_info = Paragraph(
                "<b>USAHA PASIR MAS</b><br/>Jln. Martadinata, Atambua-85711-NTT-Indonesia<br/>Telp. 081247452359",
                company_info_style
            )
            # Create header table with logo on left and info on right
            # Use precise column widths: 1.5 inches for logo, 5 inches for text
            from reportlab.lib.units import inch
            logo_width = 1.5 * inch
            info_width = 5 * inch
            header_data = [[logo, company_info]]
            header_table = Table(header_data, colWidths=[logo_width, info_width])
            header_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (0, 0), 'RIGHT'),  # Right-align logo in its cell
                ('ALIGN', (1, 0), (1, 0), 'LEFT'),   # Left-align text in its cell
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            Story.append(header_table)
        except Exception:
            # Fallback to vertical layout if there's an error
            if logo_exists:
                try:
                    logo = Image(logo_path, width=65, height=65)
                    Story.append(logo)
                except Exception:
                    pass
            Story.append(Paragraph("<b>USAHA PASIR MAS</b>", company_name_style))
            Story.append(Paragraph("Jln. Martadinata, Atambua-85711-NTT-Indonesia", company_info_style))
            Story.append(Paragraph("Telp. 081247452359", company_info_style))
    else:
        # If no logo, just show company info centered
        company_info = Paragraph(
            "<b>USAHA PASIR MAS</b><br/>Jln. Martadinata, Atambua-85711-NTT-Indonesia<br/>Telp. 081247452359",
            company_name_style  # Use the larger font style
        )
        header_data = [['', company_info, '']]
        header_table = Table(header_data, colWidths=[doc.width/4, doc.width/2, doc.width/4])
        header_table.setStyle(TableStyle([
            ('ALIGN', (1, 0), (1, 0), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        Story.append(header_table)

    # Garis ganda (double line separator)
    Story.append(Spacer(1, 0.1 * inch))
    # Create a full-width double line that spans the entire document width
    # Adjust width based on document margins for proper alignment
    separator_width = doc.width
    separator_table = Table([['']], colWidths=[separator_width], rowHeights=[3])
    separator_table.setStyle(TableStyle([
        ('LINEABOVE', (0, 0), (0, 0), 1, colors.black),
        ('LINEBELOW', (0, 0), (0, 0), 1, colors.black),
        ('TOPPADDING', (0, 0), (0, 0), 2),
        ('BOTTOMPADDING', (0, 0), (0, 0), 2),
    ]))
    Story.append(separator_table)
    Story.append(Spacer(1, 0.2 * inch))
    
    # Add report title
    report_title_style = ParagraphStyle(
        'ReportTitleStyle',
        parent=styles['Title'],
        fontSize=14,
        alignment=1,  # Center
        spaceAfter=12
    )
    Story.append(Paragraph(title.upper(), report_title_style))
    Story.append(Spacer(1, 0.2 * inch))

    # 5. Info Bulan
    filter_params = []
    for param, value in request.GET.items():
        if param not in ['page', 'sort'] and value:
            filter_params.append(f"{param}: {value}")

    month_info = ""
    if hasattr(f, 'form'):
        if 'tanggalPesan__year' in request.GET and 'tanggalPesan__month' in request.GET:
            year = request.GET.get('tanggalPesan__year')
            month = request.GET.get('tanggalPesan__month')
            try:
                indonesian_months = [
                    '', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
                    'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
                ]
                month_name_local = indonesian_months[int(month)] if 1 <= int(month) <= 12 else month
                month_info = f"Bulan: {month_name_local} {year}"
            except Exception:
                month_info = f"Bulan: {month}/{year}"
        else:
            now = datetime.now()
            indonesian_months = [
                '', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
                'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
            ]
            month_info = f"Bulan: {indonesian_months[now.month]} {now.year}"

    month_paragraph = Paragraph(month_info, styles['Normal'])
    Story.append(month_paragraph)
    Story.append(Spacer(1, 0.3 * inch))

    # 6. Data Tabel dengan penomoran otomatis
    # For rental reports, we need to include detailed item information
    if model_class == Penyewaan and not is_keuangan:
        # Custom processing for rental reports with item details
        data = []
        
        # Add main header with 7 specific columns
        main_header = ["No.", "Tanggal Acara", "Pelanggan", "Status", "Alamat", "Detail Barang", "Total Sewa"]
        data.append(main_header)        
        row_number = 1
        for row in filtered_queryset:
            # Main rental information with only required columns
            # Format detail items as combined string with Paragraph for word wrapping
            detail_items = DetailSewa.objects.filter(idPenyewaan=row)
            detail_barang_list = []
            for detail in detail_items:
                detail_barang_list.append(f"{detail.idBarang.namaBarang} ({detail.jumlahBarang})")
            detail_barang_str = ", ".join(detail_barang_list) if detail_barang_list else "-"
            
            # Use Paragraph for detail_barang to enable word wrapping
            detail_barang_paragraph = Paragraph(detail_barang_str, styles['Normal'])
            
            # Calculate total sewa (before shipping and fines)
            detail_sewa_list = DetailSewa.objects.filter(idPenyewaan=row)
            total_sewa = sum(detail.subTotal for detail in detail_sewa_list) if detail_sewa_list else 0
            
            # Format as Indonesian Rupiah
            formatted_total_sewa = "Rp {:,.2f}".format(float(total_sewa)).replace(",", "X").replace(".", ",").replace("X", ".")
            
            main_row = [
                str(row_number),
                row.tanggalAcara.strftime("%d/%m/%Y"),
                row.idPelanggan.namaPelanggan,
                row.statusSewa,
                row.idPelanggan.alamat if hasattr(row.idPelanggan, 'alamat') else "-",
                detail_barang_paragraph,
                formatted_total_sewa
            ]
            data.append(main_row)            
            row_number += 1
    else:
        # Standard processing for other reports
        # Handle dynamic column hiding for DetailSewa reports
        if model_class == DetailSewa:
            # Create table instance with request to enable dynamic column hiding
            table_instance = table_class(filtered_queryset, request=request)
        else:
            table_instance = table_class(filtered_queryset)
            
        header = [column.header for column in table_instance.columns]
        data = [header]
        
        # For DetailSewa reports, also modify data in PDF based on filters
        if model_class == DetailSewa:
            # Check filter parameters for PDF generation
            is_rusak = request.GET.get('rusak') == 'True'
            is_hilang = request.GET.get('hilang') == 'True'
            
            # Modify header and data rows if needed
            if is_rusak and not is_hilang:
                # Remove hilang columns from header
                header_indices_to_remove = []
                for i, col_header in enumerate(header):
                    if col_header in ['Hilang', 'Denda Hilang']:
                        header_indices_to_remove.append(i)
                
                # Remove columns from header (in reverse order to maintain indices)
                for i in sorted(header_indices_to_remove, reverse=True):
                    header.pop(i)
                
                # Update data with modified header
                data[0] = header
                
            elif is_hilang and not is_rusak:
                # Remove rusak columns from header
                header_indices_to_remove = []
                for i, col_header in enumerate(header):
                    if col_header in ['Rusak', 'Denda Rusak']:
                        header_indices_to_remove.append(i)
                
                # Remove columns from header (in reverse order to maintain indices)
                for i in sorted(header_indices_to_remove, reverse=True):
                    header.pop(i)
                
                # Update data with modified header
                data[0] = header        
        # Add automatic numbering and process data rows
        row_number = 1
        for row in filtered_queryset:
            bound_row = BoundRow(row, table_instance)
            data_row = []
            for column in table_instance.columns:
                # Handle automatic numbering column
                if column.name == 'nomor':
                    data_row.append(str(row_number))
                else:
                    rendered_value = bound_row.get_cell(column.name)
                    if is_keuangan and column.name == 'totalBayar':
                        if rendered_value and rendered_value != '-':
                            try:
                                formatted_value = "Rp {:,.2f}".format(float(rendered_value))\
                                    .replace(",", "X").replace(".", ",").replace("X", ".")
                                data_row.append(formatted_value)
                            except (ValueError, TypeError):
                                data_row.append(str(rendered_value))
                        else:
                            data_row.append("-")
                    # Handle totalDenda and grandTotal for Penyewaan model with proper decimal handling
                    elif model_class == Penyewaan and column.name == 'totalDenda':
                        if hasattr(row, 'totalDenda') and row.totalDenda is not None:
                            from decimal import Decimal
                            denda_value = Decimal(str(row.totalDenda))
                            formatted_value = "Rp {:,.2f}".format(float(denda_value))\
                                .replace(",", "X").replace(".", ",").replace("X", ".")
                            data_row.append(formatted_value)
                        else:
                            data_row.append("-")
                    elif model_class == Penyewaan and column.name == 'grandTotal':
                        if hasattr(row, 'grandTotal'):
                            from decimal import Decimal
                            grand_value = Decimal(str(row.grandTotal))
                            formatted_value = "Rp {:,.2f}".format(float(grand_value))\
                                .replace(",", "X").replace(".", ",").replace("X", ".")
                            data_row.append(formatted_value)
                        else:
                            data_row.append("-")
                    else:
                        # Wrap content in Paragraph for proper word wrapping
                        data_row.append(Paragraph(str(rendered_value), styles['Normal']))
                        
            # For DetailSewa reports, also modify data rows based on filters
            if model_class == DetailSewa:
                # Check filter parameters for PDF generation
                is_rusak = request.GET.get('rusak') == 'True'
                is_hilang = request.GET.get('hilang') == 'True'
                
                # Modify data row if needed
                if is_rusak and not is_hilang:
                    # Remove hilang columns from data row
                    # Find indices of columns to remove
                    columns_list = list(table_instance.columns)
                    data_indices_to_remove = []
                    for i, column in enumerate(columns_list):
                        if column.name in ['jumlahHilang', 'dendaHilang']:
                            data_indices_to_remove.append(i)
                    
                    # Remove columns from data row (in reverse order to maintain indices)
                    for i in sorted(data_indices_to_remove, reverse=True):
                        if i < len(data_row):  # Make sure index is valid
                            data_row.pop(i)
                            
                elif is_hilang and not is_rusak:
                    # Remove rusak columns from data row
                    # Find indices of columns to remove
                    columns_list = list(table_instance.columns)
                    data_indices_to_remove = []
                    for i, column in enumerate(columns_list):
                        if column.name in ['jumlahRusak', 'dendaRusak']:
                            data_indices_to_remove.append(i)
                    
                    # Remove columns from data row (in reverse order to maintain indices)
                    for i in sorted(data_indices_to_remove, reverse=True):
                        if i < len(data_row):  # Make sure index is valid
                            data_row.pop(i)
            
            data.append(data_row)
            row_number += 1
    # Auto-fit column widths based on content with improved layout
    # Ensure table takes 100% width of available space
    col_widths = []
    if data:  # Check if we have data
        num_columns = len(data[0]) if data else 0  # Get number of columns from first row
        # Calculate available width for content columns
        available_width = doc.width
        
        # For rental reports with detailed items, use improved column widths
        if model_class == Penyewaan and not is_keuangan:
            # Define column widths for simplified rental report with 7 columns
            # Give maximum space to address and item details columns
            # Ensure total width equals available_width
            col_widths = [
                20,   # No. (small/standard)
                60,   # Tanggal Acara (small/standard)
                100,  # Pelanggan (medium)
                80,   # Status (medium)
                120,  # Alamat Pemasangan (medium space)
                120,  # Detail Barang (medium space)
                80    # Total Sewa (medium space)
            ]            # Adjust column widths to exactly match available width
            current_total = sum(col_widths)
            if current_total != available_width and current_total > 0:
                scaling_factor = available_width / current_total
                col_widths = [width * scaling_factor for width in col_widths]
        else:
            # Standard column width calculation with better distribution
            # Give more space to important columns like customer names
            if num_columns > 0:
                # Base widths for common columns
                base_widths = []
                for i in range(num_columns):
                    header_text = str(data[0][i]) if data and len(data) > 0 and len(data[0]) > i else ""
                    # Wider columns for customer-related data
                    if "pelanggan" in header_text.lower() or "customer" in header_text.lower():
                        base_widths.append(min(120, available_width / num_columns * 1.5))
                    # Narrower columns for ID/number columns
                    elif "no" in header_text.lower() or "id" in header_text.lower():
                        base_widths.append(max(30, available_width / num_columns * 0.7))
                    # Standard width for other columns
                    else:
                        base_widths.append(available_width / num_columns)
                
                # Normalize widths to fit available space exactly
                total_base_width = sum(base_widths)
                if total_base_width > 0:
                    scaling_factor = available_width / total_base_width
                    col_widths = [width * scaling_factor for width in base_widths]
                else:
                    # Fallback to equal distribution
                    col_widths = [available_width / num_columns for _ in range(num_columns)]
            else:
                col_widths = [available_width / max(1, num_columns) for _ in range(max(1, num_columns))]
        
        # Ensure we don't have negative or zero column widths
        col_widths = [max(10, width) for width in col_widths]

    # Create table with word wrapping and smaller fonts
    # Enable splitByRow for long tables that span multiple pages
    table = Table(data, repeatRows=1, colWidths=col_widths, splitByRow=1)
    table.hAlign = 'CENTER'  # Center the table on the page
    table_styles = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#FFFFE0')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('ALIGN', (0, 1), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),  # Header font size
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),  # Increased padding for header
        ('TOPPADDING', (0, 0), (-1, 0), 10),  # Increased padding for header
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('FONTSIZE', (0, 1), (-1, -1), 9),  # Content font size (9pt) for better readability
        ('LEADING', (0, 1), (-1, -1), 11),  # Line spacing for content
        ('BOTTOMPADDING', (0, 1), (-1, -1), 6),  # Increased padding for content
        ('TOPPADDING', (0, 1), (-1, -1), 6),  # Increased padding for content
        ('LEFTPADDING', (0, 0), (-1, -1), 4),  # Add left padding
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),  # Add right padding
        ('ROWBACKGROUNDS', (0, 1), (-1, -1),
         [colors.white, colors.HexColor('#f5f5f5')]),
    ]
    
    # Add word wrap to all cells to prevent overlapping
    # Use Paragraph in each cell with word wrapping for long text
    for i in range(len(data) if data else 0):
        for j in range(len(data[i]) if data and len(data) > i else 0):
            table_styles.append(('ALIGN', (j, i), (j, i), 'CENTER'))
            # Add word wrap for content rows (not header)
            if i > 0:
                table_styles.append(('WORDWRAP', (j, i), (j, i), 'LTR'))
    
    # Special styling for financial columns in non-financial reports
    if model_class == Penyewaan and data and len(data) > 0:
        # Find column indices for totalDenda and grandTotal
        header_row = data[0]
        total_denda_col = -1
        grand_total_col = -1
        
        for idx, header in enumerate(header_row):
            if isinstance(header, str) and "denda" in header.lower():
                total_denda_col = idx
            elif isinstance(header, str) and "grand" in header.lower() and "total" in header.lower():
                grand_total_col = idx
        
        # Apply special styling to financial columns
        if total_denda_col >= 0 or grand_total_col >= 0:
            for i in range(1, len(data)):
                # Bold font for grand total values
                if grand_total_col >= 0:
                    table_styles.append(('FONTNAME', (grand_total_col, i), (grand_total_col, i), 'Helvetica-Bold'))
                # Right alignment for financial values
                if total_denda_col >= 0:
                    table_styles.append(('ALIGN', (total_denda_col, i), (total_denda_col, i), 'RIGHT'))
                if grand_total_col >= 0:
                    table_styles.append(('ALIGN', (grand_total_col, i), (grand_total_col, i), 'RIGHT'))
    
    # Add special styling for rental reports with item details
    if model_class == Penyewaan and not is_keuangan:
        # Style for item details header
        table_styles.extend([
            ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#E0E0E0')),
            ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
            ('ALIGN', (1, 1), (-1, 1), 'CENTER'),
        ])
        
        # Style for item detail rows with left alignment and indentation
        if data and len(data) > 2:
            for i in range(2, len(data)):
                # Check if this is an item detail row (starts with empty cell)
                if len(data[i]) > 0 and (data[i][0] == "" or data[i][0].startswith("Jumlah:")):
                    # Left align item details
                    table_styles.extend([
                        ('ALIGN', (1, i), (-1, i), 'LEFT'),
                        ('LEFTPADDING', (1, i), (-1, i), 10),  # Indent item details
                        ('FONTSIZE', (0, i), (-1, i), 7),  # Even smaller font for details
                        ('LEADING', (0, i), (-1, i), 9),  # Tighter line spacing for details
                    ])
        
        # Ensure financial columns in rental reports are properly aligned
        # Find column indices for totalDenda and grandTotal
        if data and len(data) > 0:
            header_row = data[0]
            total_denda_col = -1
            grand_total_col = -1
            
            for idx, header in enumerate(header_row):
                if isinstance(header, str) and "denda" in header.lower():
                    total_denda_col = idx
                elif isinstance(header, str) and "grand" in header.lower() and "total" in header.lower():
                    grand_total_col = idx
            
            # Apply right alignment to financial columns
            if total_denda_col >= 0 or grand_total_col >= 0:
                for i in range(2, len(data)):  # Start from 2 to skip header and item header rows
                    if total_denda_col >= 0:
                        table_styles.append(('ALIGN', (total_denda_col, i), (total_denda_col, i), 'RIGHT'))
                    if grand_total_col >= 0:
                        table_styles.append(('ALIGN', (grand_total_col, i), (grand_total_col, i), 'RIGHT'))
                        table_styles.append(('FONTNAME', (grand_total_col, i), (grand_total_col, i), 'Helvetica-Bold'))

    if is_keuangan:
        financial_col_index = len(header) - 1
        table_styles.extend([
            ('ALIGN', (financial_col_index, 1), (financial_col_index, -1), 'RIGHT'),
            ('FONTNAME', (financial_col_index, 1), (financial_col_index, -1), 'Helvetica-Bold'),
        ])

    table.setStyle(TableStyle(table_styles))
    Story.append(table)
    Story.append(Spacer(1, 0.3 * inch))

    # 8. Financial Summary
    if is_keuangan:
        # Calculate totals with proper decimal handling
        from decimal import Decimal
        
        total_pendapatan_agg = filtered_queryset.aggregate(Sum('totalBayar'))
        total_pendapatan_raw = total_pendapatan_agg.get('totalBayar__sum')
        total_pendapatan = Decimal(str(total_pendapatan_raw)) if total_pendapatan_raw is not None else Decimal('0.00')
        
        # Calculate total denda manually since it's now a property, not a database field
        total_denda = Decimal('0.00')
        for penyewaan in filtered_queryset:
            total_denda += Decimal(str(penyewaan.totalDenda))
        
        # Calculate grand total (totalBayar + totalDenda) with consistent decimal types
        grand_total = total_pendapatan + total_denda
        
        # Format values
        pendapatan_formatted = "Rp {:,.2f}".format(total_pendapatan)\
            .replace(",", "X").replace(".", ",").replace("X", ".")
        denda_formatted = "Rp {:,.2f}".format(total_denda)\
            .replace(",", "X").replace(".", ",").replace("X", ".")
        grand_total_formatted = "Rp {:,.2f}".format(grand_total)\
            .replace(",", "X").replace(".", ",").replace("X", ".")
        
        # Create a cleaner, more professional summary table
        summary_data = [
            ["", ""],  # Empty row for spacing
            ["Total Pendapatan:", pendapatan_formatted],
            ["Total Denda:", denda_formatted],
            ["", ""],  # Empty row for spacing
            ["GRAND TOTAL:", grand_total_formatted]
        ]
        
        summary_table = Table(summary_data, colWidths=[doc.width - 180, 180])
        summary_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 1), (0, 2), 'Helvetica'),  # Regular font for labels
            ('FONTNAME', (1, 1), (1, 2), 'Helvetica'),  # Regular font for values
            ('FONTNAME', (0, 4), (1, 4), 'Helvetica-Bold'),  # Bold font for grand total
            ('FONTSIZE', (0, 1), (1, 4), 9),  # Consistent font size
            ('LINEABOVE', (0, 1), (1, 1), 1, colors.black),  # Line above first item
            ('LINEBELOW', (0, 4), (1, 4), 2, colors.black),  # Thick line below grand total
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('TOPPADDING', (0, 4), (-1, 4), 6),  # Extra padding for grand total
            ('BOTTOMPADDING', (0, 4), (-1, 4), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),  # Add left padding
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),  # Add right padding
        ]))
        Story.append(summary_table)

    Story.append(Spacer(1, 0.4 * inch))

    # 9. Closing Section – Sesekoe satu baris
    # Tanggal dalam satu baris, nama di bawahnya, tetap blok tanda tangan di kanan
    today_str = datetime.now().strftime('%d %B %Y')
    date_paragraph = Paragraph(f"Sesekoe, {today_str}", styles['Normal'])
    name_paragraph = Paragraph("<br/><br/>Meks Moruk", styles['Normal'])

    closing_data = [
        ['', date_paragraph],
        ['', name_paragraph],
    ]

    closing_table = Table(closing_data, colWidths=[doc.width - 150, 150])
    closing_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    Story.append(closing_table)

    # 10. Build Dokumen
    doc.build(Story)
    return response


# -----------------------------------------------------------------
# PDF View Laporan Penyewaan
# -----------------------------------------------------------------
@staff_member_required
def PenyewaanPDFView(request):
    return generate_reportlab_pdf(
        request, 
        PenyewaanFilter, 
        Penyewaan, 
        PenyewaanReportTable, 
        "Laporan Data Penyewaan"
    )

# -----------------------------------------------------------------
# PDF View Laporan Keuangan
# -----------------------------------------------------------------
@staff_member_required
def KeuanganPDFView(request):
    return generate_reportlab_pdf(
        request, 
        KeuanganFilter, 
        Penyewaan, 
        KeuanganReportTable, 
        "Laporan Keuangan (Pendapatan)",
        is_keuangan=True
    )

# -----------------------------------------------------------------
# PDF View Laporan Status Barang
# -----------------------------------------------------------------
@staff_member_required
def BarangPDFView(request):
    # Catatan: DetailSewa sudah menangani join ke Barang
    return generate_reportlab_pdf(
        request, 
        DetailBarangFilter, 
        DetailSewa, 
        DetailBarangReportTable, 
        "Laporan Status Barang Sewa"
    )

# -----------------------------------------------------------------
# PDF View Laporan Pelanggan
# -----------------------------------------------------------------
@staff_member_required
def PelangganPDFView(request):
    # Buat kelas filter untuk Pelanggan dengan kemampuan pencarian
    class PelangganFilterSet:
        def __init__(self, get_params, queryset):
            self.qs = queryset
            # Handle search parameter
            search_query = get_params.get('search', '')
            if search_query:
                self.qs = self.qs.filter(
                    models.Q(namaPelanggan__icontains=search_query) |
                    models.Q(noHp__icontains=search_query)
                )
    
    return generate_reportlab_pdf(
        request, 
        PelangganFilterSet, 
        Pelanggan, 
        PelangganReportTable, 
        "Laporan Data Pelanggan"
    )
# =================================================================
# CUSTOMER-FACING VIEWS
# =================================================================

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from datetime import datetime, date, timedelta
from django.contrib.humanize.templatetags.humanize import intcomma
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django import forms
from .models import Pelanggan, Barang, Penyewaan, DetailSewa
from .forms import PelangganRegisterForm, PelangganLoginForm
from .decorators import pelanggan_required


def home_pelanggan(request):
    """Display home page with static content"""
    context = {}
    return render(request, 'pelanggan/home.html', context)


def katalog_barang(request):
    """Display catalog of available products"""
    barang_list = Barang.objects.all().order_by('namaBarang')
    
    context = {
        'barang_list': barang_list,
    }
    return render(request, 'pelanggan/barang.html', context)


def add_to_cart(request, pk):
    """Add item to cart"""
    # Check if user is authenticated
    if 'pelanggan_id' not in request.session:
        messages.error(request, 'Anda harus login terlebih dahulu untuk menambahkan barang ke keranjang.')
        return redirect('login_pelanggan')
    
    if request.method == 'POST':
        try:
            barang = get_object_or_404(Barang, idBarang=pk)
            quantity = int(request.POST.get('quantity', 1))
            
            # Validate quantity
            if quantity <= 0:
                messages.error(request, 'Jumlah barang harus lebih dari 0.')
                return redirect('katalog_barang')
            
            if quantity > barang.stok:
                messages.error(request, f'Maaf, stok hanya tersedia {barang.stok} unit.')
                return redirect('katalog_barang')
            
            # Get cart from session
            cart = get_cart(request)
            
            # Add or update item in cart
            if str(pk) in cart:
                # Check if total quantity would exceed stock
                current_qty = cart[str(pk)]['quantity']
                if current_qty + quantity > barang.stok:
                    messages.error(request, f'Maaf, stok hanya tersedia {barang.stok} unit. Anda sudah memiliki {current_qty} unit di keranjang.')
                    return redirect('katalog_barang')
                cart[str(pk)]['quantity'] += quantity
            else:
                cart[str(pk)] = {
                    'barang_id': pk,
                    'quantity': quantity,
                    'harga': float(barang.harga),
                    'nama': barang.namaBarang,
                }
            
            # Save cart to session
            save_cart(request, cart)
            messages.success(request, f'{barang.namaBarang} berhasil ditambahkan ke keranjang.')
            
        except ValueError:
            messages.error(request, 'Jumlah barang tidak valid.')
        except Exception as e:
            messages.error(request, 'Terjadi kesalahan saat menambahkan barang ke keranjang.')
    
    return redirect('katalog_barang')


def get_cart(request):
    """Get cart from session or initialize empty cart"""
    cart = request.session.get('cart', {})
    return cart

def save_cart(request, cart):
    """Save cart to session"""
    request.session['cart'] = cart
    request.session.modified = True

def get_cart_count(request):
    """Get total number of items in cart"""
    cart = get_cart(request)
    return sum(item['quantity'] for item in cart.values())

def get_pelanggan(request):
    """Get pelanggan from session"""
    pelanggan_id = request.session.get('pelanggan_id')
    if pelanggan_id:
        try:
            return Pelanggan.objects.get(idPelanggan=pelanggan_id)
        except Pelanggan.DoesNotExist:
            return None
    return None

def view_cart(request):
    """Display cart items"""
    cart = get_cart(request)
    
    # Prepare cart items with full barang objects and calculated subtotals
    cart_items = []
    total_amount = 0
    
    for item_id, item_data in cart.items():
        try:
            barang = Barang.objects.get(idBarang=item_data['barang_id'])
            subtotal = barang.harga * item_data['quantity']
            total_amount += subtotal
            
            cart_items.append({
                'barang': barang,
                'quantity': item_data['quantity'],
                'subtotal': subtotal,
            })
        except Barang.DoesNotExist:
            # Remove invalid items from cart
            del cart[item_id]
            save_cart(request, cart)
    
    context = {
        'cart_items': cart_items,
        'total_amount': total_amount,
    }
    return render(request, 'pelanggan/cart.html', context)


@pelanggan_required
def checkout(request):
    """Display checkout page with cart items and rental form"""
    cart = get_cart(request)
    
    # Get pelanggan from session
    pelanggan = get_pelanggan(request)
    
    # Prepare cart items with full barang objects and calculated subtotals
    cart_items = []
    total_daily_amount = 0
    
    for item_id, item_data in cart.items():
        try:
            barang = Barang.objects.get(idBarang=item_data['barang_id'])
            subtotal = barang.harga * item_data['quantity']
            total_daily_amount += subtotal
            
            cart_items.append({
                'barang': barang,
                'quantity': item_data['quantity'],
                'subtotal': subtotal,
            })
        except Barang.DoesNotExist:
            # Remove invalid items from cart
            del cart[item_id]
            save_cart(request, cart)
    
    context = {
        'cart_items': cart_items,
        'total_daily_amount': total_daily_amount,
        'today': date.today().strftime('%Y-%m-%d'),
        'pelanggan': pelanggan,  # Pass pelanggan data to template
    }
    return render(request, 'pelanggan/checkout.html', context)


@pelanggan_required
@transaction.atomic
def process_checkout(request):
    """Process the rental form and create penyewaan and detailsewa records"""
    if request.method == 'POST':
        try:
            # Get cart
            cart = get_cart(request)
            if not cart:
                messages.error(request, 'Keranjang Anda kosong. Silakan tambahkan barang terlebih dahulu.')
                return redirect('checkout')
            
            # Get pelanggan from session
            pelanggan = get_pelanggan(request)
            
            # Get form data (alamatPemasangan, tanggalAcara, durasiSewa only)
            alamat_pemasangan = request.POST.get('alamatPemasangan', '').strip()
            tanggal_acara_str = request.POST.get('tanggalAcara', '')
            durasi_sewa_str = request.POST.get('durasiSewa', '')
            
            # Validate required fields
            if not all([alamat_pemasangan, tanggal_acara_str, durasi_sewa_str]):
                messages.error(request, 'Semua field wajib diisi.')
                return redirect('checkout')
            
            # Validate and parse tanggal_acara
            try:
                tanggal_acara = datetime.strptime(tanggal_acara_str, '%Y-%m-%d').date()
                if tanggal_acara < date.today():
                    messages.error(request, 'Tanggal acara harus hari ini atau di masa depan.')
                    return redirect('checkout')
                
                # H-3 Validation: Check if booking is made at least 3 days before event
                tanggal_pesan = date.today()
                selisih_hari = (tanggal_acara - tanggal_pesan).days
                if selisih_hari < 3:
                    messages.error(request, 'Pemesanan harus dilakukan minimal H-3 sebelum tanggal acara.')
                    return redirect('checkout')
            except ValueError:
                messages.error(request, 'Format tanggal acara tidak valid.')
                return redirect('checkout')
            
            # Validate and parse durasi_sewa
            try:
                durasi_sewa = int(durasi_sewa_str)
                if durasi_sewa <= 0:
                    messages.error(request, 'Durasi sewa harus lebih dari 0 hari.')
                    return redirect('checkout')
            except ValueError:
                messages.error(request, 'Durasi sewa harus berupa angka.')
                return redirect('checkout')
            
            # Calculate tanggal_pembongkaran
            tanggal_pembongkaran = tanggal_acara + timedelta(days=durasi_sewa)
            
            # Check if all items in cart are still available
            for item_id, item_data in cart.items():
                try:
                    barang = Barang.objects.get(idBarang=item_data['barang_id'])
                    if item_data['quantity'] > barang.stok:
                        messages.error(request, f'Stok untuk {barang.namaBarang} tidak mencukupi. Silakan perbarui keranjang Anda.')
                        return redirect('checkout')
                except Barang.DoesNotExist:
                    messages.error(request, 'Ada barang dalam keranjang yang tidak lagi tersedia. Silakan perbarui keranjang Anda.')
                    return redirect('checkout')
            
            # Calculate total amount based on daily rate and duration
            total_daily_amount = 0
            for item_id, item_data in cart.items():
                barang = Barang.objects.get(idBarang=item_data['barang_id'])
                subtotal = barang.harga * item_data['quantity']
                total_daily_amount += subtotal
            
            total_amount = total_daily_amount * durasi_sewa
            
            # Create Penyewaan
            try:
                penyewaan = Penyewaan.objects.create(
                    idPelanggan=pelanggan,
                    tanggalAcara=tanggal_acara,
                    durasiSewa=durasi_sewa,
                    alamatPemasangan=alamat_pemasangan,
                    tanggalPembongkaran=tanggal_pembongkaran,
                    statusSewa='Pending',  # Default status
                    totalBayar=total_amount,  # Set calculated total
                )
            except Exception as e:
                messages.error(request, f'Gagal membuat data penyewaan: {str(e)}')
                return redirect('checkout')
            
            # Create DetailSewa for each item in cart
            try:
                for item_id, item_data in cart.items():
                    barang = Barang.objects.get(idBarang=item_data['barang_id'])
                    detail_sewa = DetailSewa.objects.create(
                        idPenyewaan=penyewaan,
                        idBarang=barang,
                        jumlahBarang=item_data['quantity'],
                        jumlahRusak=0,  # Default no damaged items
                        jumlahHilang=0,  # Default no lost items
                        subTotal=None,  # Will be calculated by DetailSewa.save()
                    )
            except Exception as e:
                messages.error(request, f'Gagal menyimpan detail sewa: {str(e)}')
                # If there's an error creating DetailSewa, we should delete the Penyewaan
                penyewaan.delete()
                return redirect('checkout')
            
            # Clear cart
            request.session['cart'] = {}
            request.session.modified = True
            
            # Success message
            messages.success(request, f'Sewa berhasil diajukan dengan ID #{penyewaan.idPenyewaan}. Total biaya: Rp {total_amount:,}. Silakan tunggu konfirmasi dari admin.')
            return redirect('rental_history')
            
        except Exception as e:
            messages.error(request, f'Terjadi kesalahan saat memproses sewa: {str(e)}')
            return redirect('checkout')
    
    return redirect('checkout')

@pelanggan_required
def rental_history(request):
    """Display rental history for logged in user"""
    # Get pelanggan from session
    pelanggan = get_pelanggan(request)
    # Get all penyewaan for this pelanggan
    penyewaan_list = Penyewaan.objects.filter(idPelanggan=pelanggan).order_by('-tanggalPesan')
    
    context = {
        'penyewaan_list': penyewaan_list,
    }
    return render(request, 'pelanggan/rental_history.html', context)

@pelanggan_required
def rental_detail(request, pk):
    """Display rental detail for a specific penyewaan"""
    # Check if user is authenticated
    if 'pelanggan_id' not in request.session:
        messages.error(request, 'Anda harus login terlebih dahulu.')
        return redirect('login_pelanggan')
    
    # Get pelanggan from session
    pelanggan = get_pelanggan(request)
    if not pelanggan:
        messages.error(request, 'Data pelanggan tidak ditemukan.')
        return redirect('login_pelanggan')
    
    # Get penyewaan that belongs to this pelanggan
    penyewaan = get_object_or_404(Penyewaan, idPenyewaan=pk, idPelanggan=pelanggan)
    detail_sewa_list = DetailSewa.objects.filter(idPenyewaan=penyewaan)
    
    # Calculate subtotal (sum of all detail subtotals)
    subtotal = sum(detail.subTotal for detail in detail_sewa_list)
    
    context = {
        'penyewaan': penyewaan,
        'detail_sewa_list': detail_sewa_list,
        'subtotal': subtotal,
    }
    return render(request, 'pelanggan/rental_detail.html', context)


@pelanggan_required
def submit_feedback(request, pk):
    """Submit feedback for a specific penyewaan"""
    if request.method == 'POST':
        # Check if user is authenticated
        if 'pelanggan_id' not in request.session:
            messages.error(request, 'Anda harus login terlebih dahulu.')
            return redirect('login_pelanggan')
        
        # Get pelanggan from session
        pelanggan = get_pelanggan(request)
        if not pelanggan:
            messages.error(request, 'Data pelanggan tidak ditemukan.')
            return redirect('login_pelanggan')
        
        # Get penyewaan that belongs to this pelanggan
        penyewaan = get_object_or_404(Penyewaan, idPenyewaan=pk, idPelanggan=pelanggan)
        
        # Check if status is Completed
        if penyewaan.statusSewa != 'Completed':
            messages.error(request, 'Feedback hanya dapat diberikan untuk pesanan yang telah selesai.')
            return redirect('rental_detail', pk=pk)
        
        # Get feedback from form
        feedback = request.POST.get('feedback', '').strip()
        
        # Validate feedback
        if not feedback:
            messages.error(request, 'Feedback tidak boleh kosong.')
            return redirect('rental_detail', pk=pk)
        
        # Update feedback
        penyewaan.feedback = feedback
        penyewaan.save()
        
        messages.success(request, 'Feedback berhasil dikirim. Terima kasih atas masukan Anda!')
        return redirect('rental_detail', pk=pk)
    
    return redirect('rental_detail', pk=pk)


@pelanggan_required
def cancel_order(request, pk):
    """Cancel a pending or confirmed order and restore stock"""
    if request.method == 'POST':
        # Check if user is authenticated
        if 'pelanggan_id' not in request.session:
            messages.error(request, 'Anda harus login terlebih dahulu.')
            return redirect('login_pelanggan')
        
        # Get pelanggan from session
        pelanggan = get_pelanggan(request)
        if not pelanggan:
            messages.error(request, 'Data pelanggan tidak ditemukan.')
            return redirect('login_pelanggan')
        
        # Get penyewaan that belongs to this pelanggan
        penyewaan = get_object_or_404(Penyewaan, idPenyewaan=pk, idPelanggan=pelanggan)
        
        # Check if status is Pending or Confirmed
        if penyewaan.statusSewa not in ['Pending', 'Confirmed']:
            messages.error(request, 'Hanya pesanan dengan status Menunggu Konfirmasi atau Dikonfirmasi yang dapat dibatalkan.')
            return redirect('rental_history')
        
        # Update status to Cancelled
        penyewaan.statusSewa = 'Cancelled'
        penyewaan.save()
        
        # Restore stock for all items in the order
        from django.db.models import F
        from core.models import Barang
        for detail in penyewaan.detailsewa_set.all():
            Barang.objects.filter(pk=detail.idBarang.pk).update(stok=F('stok') + detail.jumlahBarang)
        
        messages.success(request, 'Pesanan berhasil dibatalkan dan stok telah dikembalikan.')
        return redirect('rental_history')
    
    return redirect('rental_history')

@pelanggan_required
def remove_item(request, pk):
    """Remove an item from a pending order"""
    if request.method == 'POST':
        # Check if user is authenticated
        if 'pelanggan_id' not in request.session:
            messages.error(request, 'Anda harus login terlebih dahulu.')
            return redirect('login_pelanggan')
        
        # Get pelanggan from session
        pelanggan = get_pelanggan(request)
        if not pelanggan:
            messages.error(request, 'Data pelanggan tidak ditemukan.')
            return redirect('login_pelanggan')
        
        # Get detail sewa
        detail_sewa = get_object_or_404(DetailSewa, idDetailSewa=pk)
        
        # Get penyewaan that belongs to this pelanggan
        penyewaan = get_object_or_404(Penyewaan, idPenyewaan=detail_sewa.idPenyewaan.idPenyewaan, idPelanggan=pelanggan)
        
        # Check if status is Pending
        if penyewaan.statusSewa != 'Pending':
            messages.error(request, 'Hanya item dari pesanan dengan status Menunggu Konfirmasi yang dapat dihapus.')
            return redirect('rental_detail', pk=penyewaan.idPenyewaan)
        
        # Delete the detail sewa (the model's delete method will handle stock adjustment)
        detail_sewa.delete()
        
        # Recalculate total bayar for the penyewaan
        detail_sewa_list = DetailSewa.objects.filter(idPenyewaan=penyewaan)
        subtotal = sum(detail.subTotal for detail in detail_sewa_list)
        penyewaan.totalBayar = subtotal
        penyewaan.save()
        
        messages.success(request, 'Item berhasil dihapus dari pesanan.')
        return redirect('rental_detail', pk=penyewaan.idPenyewaan)
    
    return redirect('rental_detail', pk=request.GET.get('penyewaan_id', 0))


def akun_pelanggan(request):
    """Display customer account profile"""
    # Check if user is authenticated
    if 'pelanggan_id' not in request.session:
        messages.error(request, 'Anda harus login terlebih dahulu.')
        return redirect('login_pelanggan')
    
    # Get pelanggan from session
    pelanggan = get_pelanggan(request)
    if not pelanggan:
        messages.error(request, 'Data pelanggan tidak ditemukan.')
        return redirect('login_pelanggan')
    
    context = {
        'pelanggan': pelanggan,
    }
    return render(request, 'pelanggan/akun.html', context)


@pelanggan_required
def update_cart(request, pk):
    """Update item quantity in cart"""
    if request.method == 'POST':
        try:
            # Get cart from session
            cart = get_cart(request)
            
            # Check if item exists in cart
            if str(pk) not in cart:
                messages.error(request, 'Item tidak ditemukan di keranjang.')
                return redirect('view_cart')
            
            # Get action and current item
            action = request.POST.get('action')
            quantity_str = request.POST.get('quantity')
            item = cart[str(pk)]
            barang = get_object_or_404(Barang, idBarang=pk)
            
            # Handle manual quantity input
            if quantity_str is not None:
                try:
                    new_quantity = int(quantity_str)
                    if new_quantity < 1:
                        messages.error(request, 'Jumlah barang minimal 1.')
                        return redirect('view_cart')
                    elif new_quantity > barang.stok:
                        messages.error(request, f'Stok {barang.namaBarang} hanya tersedia {barang.stok} unit.')
                        return redirect('view_cart')
                    else:
                        cart[str(pk)]['quantity'] = new_quantity
                        messages.success(request, f'Jumlah {barang.namaBarang} berhasil diubah menjadi {new_quantity}.')
                except ValueError:
                    messages.error(request, 'Jumlah barang tidak valid.')
                    return redirect('view_cart')
            # Handle increment/decrement actions
            elif action:
                current_quantity = item['quantity']
                if action == 'increase':
                    if current_quantity < barang.stok:
                        cart[str(pk)]['quantity'] += 1
                        messages.success(request, f'Jumlah {barang.namaBarang} berhasil ditambah.')
                    else:
                        messages.error(request, f'Stok {barang.namaBarang} hanya tersedia {barang.stok} unit.')
                elif action == 'decrease':
                    if current_quantity > 1:
                        cart[str(pk)]['quantity'] -= 1
                        messages.success(request, f'Jumlah {barang.namaBarang} berhasil dikurangi.')
                    else:
                        # If quantity is 1, remove the item
                        del cart[str(pk)]
                        messages.success(request, f'{barang.namaBarang} berhasil dihapus dari keranjang.')
            
            # Save updated cart
            save_cart(request, cart)
            
        except Exception as e:
            messages.error(request, 'Terjadi kesalahan saat memperbarui keranjang.')
    
    return redirect('view_cart')

@pelanggan_required
def remove_from_cart(request, pk):
    """Remove item from cart"""
    if request.method == 'POST':
        try:
            # Get cart from session
            cart = get_cart(request)
            
            # Check if item exists in cart
            if str(pk) in cart:
                barang = get_object_or_404(Barang, idBarang=pk)
                del cart[str(pk)]
                save_cart(request, cart)
                messages.success(request, f'{barang.namaBarang} berhasil dihapus dari keranjang.')
            else:
                messages.error(request, 'Item tidak ditemukan di keranjang.')
                
        except Exception as e:
            messages.error(request, 'Terjadi kesalahan saat menghapus item dari keranjang.')
    
    return redirect('view_cart')

def register_pelanggan(request):
    if request.method == 'POST':
        form = PelangganRegisterForm(request.POST)
        if form.is_valid():
            pelanggan = form.save()
            messages.success(request, 'Registrasi berhasil! Silakan login.')
            return redirect('login_pelanggan')
    else:
        form = PelangganRegisterForm()
    
    context = {
        'form': form,
    }
    return render(request, 'pelanggan/register.html', context)

def login_pelanggan(request):
    if request.method == 'POST':
        form = PelangganLoginForm(request.POST)
        if form.is_valid():
            noHp = form.cleaned_data['noHp']
            password = form.cleaned_data['password']
            
            # Use Django's authenticate function with our custom backend
            from django.contrib.auth import authenticate, login
            pelanggan = authenticate(request, noHp=noHp, password=password)
            
            if pelanggan is not None:
                # Store pelanggan in session
                request.session['pelanggan_id'] = pelanggan.idPelanggan
                messages.success(request, 'Login berhasil!')
                return redirect('home_pelanggan')
            else:
                messages.error(request, 'Nomor HP atau password salah.')
        else:
            # Form is not valid, errors will be displayed in template
            pass
    else:
        form = PelangganLoginForm()
    
    context = {
        'form': form,
    }
    return render(request, 'pelanggan/login.html', context)

def logout_pelanggan(request):
    # Remove pelanggan from session
    if 'pelanggan_id' in request.session:
        del request.session['pelanggan_id']
    messages.success(request, 'Anda telah logout.')
    return redirect('home_pelanggan')

from .decorators import pelanggan_required

@pelanggan_required


def delete_order(request, order_id):
    from django.shortcuts import get_object_or_404, redirect
    from django.contrib import messages
    # Mengambil ID pelanggan dari session
    pelanggan_id = request.session.get('pelanggan_id')
    if not pelanggan_id:
        return redirect('login_pelanggan')
        
    penyewaan = get_object_or_404(Penyewaan, idPenyewaan=order_id, idPelanggan__idPelanggan=pelanggan_id)
    
    if penyewaan.statusSewa == 'Cancelled':
        penyewaan.delete()
        messages.success(request, "Riwayat pesanan berhasil dihapus.")
    else:
        messages.error(request, "Hanya pesanan yang sudah dibatalkan yang dapat dihapus.")
    return redirect('rental_history')


