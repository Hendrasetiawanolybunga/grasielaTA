import django_tables2 as tables
from .models import Penyewaan, DetailSewa, Barang, Pelanggan
from django_tables2.utils import A
from django.utils.safestring import mark_safe

class PenyewaanReportTable(tables.Table):
    # Automatic numbering column
    nomor = tables.Column(empty_values=(), verbose_name="No.", orderable=False)
    
    # Required columns as per specifications
    tanggalAcara = tables.DateColumn(verbose_name="Tanggal Acara", format="d/m/Y")
    pelanggan = tables.Column(accessor=A('idPelanggan.namaPelanggan'), verbose_name="Pelanggan")
    statusSewa = tables.Column(verbose_name="Status")
    alamat = tables.Column(accessor=A('idPelanggan.alamat'), verbose_name="Alamat")
    
    # We'll handle detail barang in the PDF generation, not in the table

    def render_nomor(self):
        # Render the row number based on the current row
        if hasattr(self, 'row'):
            return str(self.row._index + 1)
        return ""

    class Meta:
        model = Penyewaan
        template_name = "django_tables2/bootstrap4.html"
        fields = ('nomor', 'tanggalAcara', 'pelanggan', 'statusSewa', 'alamat')
        attrs = {"class": "table table-bordered table-striped"}

class RupiahColumn(tables.Column):
    def render(self, value):
        if value is None:
            return "-"
        # Format as Indonesian Rupiah: Rp X.XXX.XXX,XX
        formatted_value = "Rp {:,.2f}".format(float(value)).replace(",", "X").replace(".", ",").replace("X", ".")
        return formatted_value

class KeuanganReportTable(tables.Table):
    # Automatic numbering column
    nomor = tables.Column(empty_values=(), verbose_name="No.", orderable=False)
    
    tanggalPesan = tables.DateColumn(verbose_name="Tanggal", format="d/m/Y")
    pelanggan = tables.Column(accessor=A('idPelanggan.namaPelanggan'), verbose_name="Pelanggan")
    statusSewa = tables.Column(verbose_name="Status")
    totalBayar = RupiahColumn(verbose_name="Pendapatan")
    totalDenda = RupiahColumn(verbose_name="Denda")
    grandTotal = RupiahColumn(verbose_name="Total")
    
    def render_nomor(self):
        # Render the row number based on the current row
        if hasattr(self, 'row'):
            return str(self.row._index + 1)
        return ""

    class Meta:
        model = Penyewaan
        template_name = "django_tables2/bootstrap4.html"
        fields = ('nomor', 'tanggalPesan', 'pelanggan', 'statusSewa', 'totalBayar', 'totalDenda', 'grandTotal')
        attrs = {"class": "table table-bordered table-striped"}

class BarangReportTable(tables.Table):
    # Automatic numbering column
    nomor = tables.Column(empty_values=(), verbose_name="No.", orderable=False)
    
    namaBarang = tables.Column(verbose_name="Nama Barang")
    ukuran = tables.Column(verbose_name="Ukuran")
    stok = tables.Column(verbose_name="Stok Saat Ini")
    harga = tables.Column(verbose_name="Harga")
    
    def render_nomor(self):
        # Render the row number based on the current row
        if hasattr(self, 'row'):
            return str(self.row._index + 1)
        return ""
    
    class Meta:
        model = Barang
        template_name = "django_tables2/bootstrap4.html"
        fields = ('nomor', 'namaBarang', 'ukuran', 'stok', 'harga')
        attrs = {"class": "table table-bordered table-striped"}

class DetailBarangReportTable(tables.Table):
    # Automatic numbering column
    nomor = tables.Column(empty_values=(), verbose_name="No.", orderable=False)
    
    # Mengambil data dari DetailSewa
    tanggalAcara = tables.DateColumn(accessor=A('idPenyewaan.tanggalAcara'), verbose_name="Tgl Acara", format="d/m/Y")
    namaBarang = tables.Column(accessor=A('idBarang.namaBarang'), verbose_name="Barang")
    jumlahBarang = tables.Column(verbose_name="Jumlah")
    jumlahRusak = tables.Column(verbose_name="Rusak")
    jumlahHilang = tables.Column(verbose_name="Hilang")

    def __init__(self, *args, **kwargs):
        request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)
        if request:
            # Ambil nilai checkbox (BooleanFilter biasanya mengirim 'on', 'True', atau True)
            show_rusak = request.GET.get('rusak') in ['True', 'on', '1']
            show_hilang = request.GET.get('hilang') in ['True', 'on', '1']

            # Jika filter aktif, tapi salah satu tidak dicentang, buang kolomnya
            if show_rusak and not show_hilang:
                self.columns.hide('jumlahHilang')
                self.columns.hide('dendaHilang')
            elif show_hilang and not show_rusak:
                self.columns.hide('jumlahRusak')
                self.columns.hide('dendaRusak')
    def render_nomor(self):
        # Render the row number based on the current row
        if hasattr(self, 'row'):
            return str(self.row._index + 1)
        return ""

    class Meta:
        model = DetailSewa
        template_name = "django_tables2/bootstrap4.html"
        fields = ('nomor', 'tanggalAcara', 'namaBarang', 'jumlahBarang', 'jumlahRusak', 'jumlahHilang')
        attrs = {"class": "table table-bordered table-striped"}
class PelangganReportTable(tables.Table):
    # Automatic numbering column
    nomor = tables.Column(empty_values=(), verbose_name="No.", orderable=False)
    
    namaPelanggan = tables.Column(verbose_name="Nama Pelanggan")
    alamat = tables.Column(verbose_name="Alamat")
    noHp = tables.Column(verbose_name="No. HP")
    
    def render_nomor(self):
        # Render the row number based on the current row
        if hasattr(self, 'row'):
            return str(self.row._index + 1)
        return ""

    class Meta:
        model = Pelanggan
        template_name = "django_tables2/bootstrap4.html"
        fields = ('nomor', 'namaPelanggan', 'alamat', 'noHp')
        attrs = {"class": "table table-bordered table-striped"}
