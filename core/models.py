from django.db import models
from django.db.models import F
from django.contrib.auth.hashers import make_password, check_password
from datetime import timedelta

class Pelanggan(models.Model):
    idPelanggan = models.AutoField(primary_key=True)
    namaPelanggan = models.CharField(max_length=50)
    noHp = models.CharField(max_length=15, unique=True)  # Digunakan sebagai username
    alamat = models.TextField(default='')  # Alamat pelanggan
    password = models.CharField(max_length=128)  # Untuk menyimpan hash password
    last_login = models.DateTimeField(null=True, blank=True)    
    class Meta:
        verbose_name = "Pelanggan"
        verbose_name_plural = "Pelanggan"
    
    def __str__(self):
        return self.namaPelanggan
    
    @property
    def is_authenticated(self):
        return True
    
    def set_password(self, raw_password):
        self.password = make_password(raw_password)
    
    def check_password(self, raw_password):
        return check_password(raw_password, self.password)
    

class Barang(models.Model):
    idBarang = models.AutoField(primary_key=True)
    namaBarang = models.CharField(max_length=50)
    harga = models.DecimalField(max_digits=10, decimal_places=2)
    stok = models.PositiveIntegerField()
    deskripsi = models.CharField(max_length=200)
    ukuran = models.CharField(max_length=30)
    foto = models.ImageField(upload_to='foto_barang/',blank=True,null=True,verbose_name="Foto Produk")

    class Meta:
        verbose_name = "Barang"
        verbose_name_plural = "Barang"
    
    def __str__(self):
        return self.namaBarang
    
class Penyewaan(models.Model):
    idPenyewaan = models.AutoField(primary_key=True)
    tanggalPesan = models.DateField(auto_now_add=True)
    tanggalAcara = models.DateField()
    durasiSewa = models.PositiveIntegerField()
    # Null=True dan blank=True agar bisa diisi otomatis di Admin
    totalBayar = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    totalDenda = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Total Denda")
    ongkosKirim = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Ongkos Kirim")
    statusSewa = models.CharField(max_length=20, choices=[
        ('Pending', 'Pending Confirmation'), # Ubah label dari 'Pending' menjadi 'Pending Confirmation'
        ('Confirmed', 'Confirmed'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),    ])
    feedback = models.TextField(blank=True, null=True)
    alamatPemasangan = models.CharField(max_length=200)
    tanggalPembongkaran = models.DateField()
    idPelanggan = models.ForeignKey(Pelanggan, on_delete=models.CASCADE)
    class Meta:
        verbose_name = "Penyewaan"
        verbose_name_plural = "Penyewaan"
    
    def __str__(self):
        return f'Sewa {self.idPenyewaan} oleh {self.idPelanggan.namaPelanggan}'
    
    def save(self, *args, **kwargs):
        # Automatically calculate tanggalPembongkaran
        if self.tanggalAcara and self.durasiSewa:
            self.tanggalPembongkaran = self.tanggalAcara + timedelta(days=self.durasiSewa + 1)
            
        # Simpan status lama jika ini adalah update
        if self.pk:
            old_status = Penyewaan.objects.get(pk=self.pk).statusSewa
        else:
            old_status = None
            
        super().save(*args, **kwargs)
        
        # Jika status berubah menjadi 'Completed', sesuaikan stok barang
        if old_status != 'Completed' and self.statusSewa == 'Completed':
            for detail in self.detailsewa_set.all():
                # Barang yang kembali adalah total sewa dikurangi yang rusak/hilang
                jumlah_kembali = detail.jumlahBarang - (detail.jumlahRusak + detail.jumlahHilang)
                if jumlah_kembali > 0:
                    Barang.objects.filter(pk=detail.idBarang.pk).update(stok=F('stok') + jumlah_kembali)
    @property
    def tanggalPembongkaranTerhitung(self):
        """Calculate the actual tanggal pembongkaran (H + durasi + 1)"""
        return self.tanggalAcara + timedelta(days=self.durasiSewa + 1)
    
    @property
    def totalDenda(self):
        """Calculate the total denda: sum of (jumlahRusak * dendaRusak) + (jumlahHilang * dendaHilang) for all detail items"""
        total_denda = 0
        for detail in self.detailsewa_set.all():
            denda_rusak = (detail.jumlahRusak or 0) * (detail.dendaRusak or 0)
            denda_hilang = (detail.jumlahHilang or 0) * (detail.dendaHilang or 0)
            total_denda += denda_rusak + denda_hilang
        return total_denda
    
    @property
    def grandTotal(self):
        """Calculate the grand total: totalBayar + ongkosKirim + totalDenda"""
        total_bayar = self.totalBayar or 0
        ongkos_kirim = self.ongkosKirim or 0
        total_denda = self.totalDenda
        return total_bayar + ongkos_kirim + total_denda

class DetailSewa(models.Model):
    idDetailSewa = models.AutoField(primary_key=True)
    idPenyewaan = models.ForeignKey(Penyewaan, on_delete=models.CASCADE)
    idBarang = models.ForeignKey(Barang, on_delete=models.CASCADE)
    jumlahBarang = models.PositiveIntegerField()
    jumlahRusak = models.PositiveIntegerField(default=0, verbose_name="Jumlah Rusak")
    jumlahHilang = models.PositiveIntegerField(default=0, verbose_name="Jumlah Hilang")
    # Field baru untuk denda per item detail (misalnya, untuk laporan)
    dendaRusak = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Denda Rusak per Item")
    dendaHilang = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Denda Hilang per Item")
    # Null=True dan blank=True agar bisa dihitung otomatis di Admin
    subTotal = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    def save(self, *args, **kwargs):
        # Pastikan idBarang tersedia sebelum melakukan operasi stok
        if not self.idBarang:
            super().save(*args, **kwargs)
            return

        # Perbaikan: Hapus rusak_hilang_adjustment. Stok hanya dipengaruhi oleh jumlahBarang.
        if self.pk:
            # Update: Hitung selisih jumlahBarang saja
            original = DetailSewa.objects.get(pk=self.pk)
            stok_adjustment = original.jumlahBarang - self.jumlahBarang
        else:
            # Baru: Kurangi stok sebesar jumlah yang disewa
            stok_adjustment = -self.jumlahBarang

        # Hitung SubTotal
        if self.idBarang and self.jumlahBarang is not None:
            self.subTotal = self.idBarang.harga * self.jumlahBarang

        super().save(*args, **kwargs)

        # Validasi stok: cek apakah stok_adjustment akan membuat stok < 0
        barang = self.idBarang
        current_stock = barang.stok
        new_stock = current_stock + stok_adjustment
        
        if new_stock < 0:
            # Batalkan penyimpanan dan raise error
            from django.core.exceptions import ValidationError
            raise ValidationError(f"Tidak cukup stok untuk {barang.namaBarang}. Stok tersedia: {current_stock}, dibutuhkan: {-stok_adjustment}")

        # Jalankan update stok secara atomik
        Barang.objects.filter(pk=self.idBarang.pk).update(stok=F('stok') + stok_adjustment)
        
    def delete(self, *args, **kwargs):
        # --- Logika Pengembalian Stok saat DetailSewa dihapus ---
        barang = self.idBarang
        # Kembalikan jumlah barang yang disewa ke stok
        Barang.objects.filter(pk=barang.pk).update(stok=F('stok') + self.jumlahBarang)
        
        # Hapus DetailSewa
        super().delete(*args, **kwargs)

    class Meta:
        verbose_name = "Detail Sewa"
        verbose_name_plural = "Detail Sewa"

    def __str__(self):
        return f'Detail Sewa {self.idDetailSewa} untuk Sewa {self.idPenyewaan.idPenyewaan}'