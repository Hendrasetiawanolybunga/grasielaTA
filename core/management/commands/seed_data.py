from django.core.management.base import BaseCommand
from core.models import Pelanggan, Barang, Penyewaan, DetailSewa
from django.utils import timezone
from datetime import timedelta
import decimal

class Command(BaseCommand):
    help = 'Mengisi data dummy untuk testing (3 record per model)'

    def handle(self, *args, **kwargs):
        self.stdout.write("Menghapus data lama...")
        DetailSewa.objects.all().delete()
        Penyewaan.objects.all().delete()
        Barang.objects.all().delete()
        Pelanggan.objects.all().delete()

        # 1. Dummy Pelanggan
        p1 = Pelanggan(namaPelanggan="Budi Santoso", noHp="08123456789", alamat="Jl. Merdeka No. 1")
        p1.set_password("password123")
        p1.save()
        
        p2 = Pelanggan(namaPelanggan="Siti Aminah", noHp="08567891234", alamat="Jl. Mawar No. 12")
        p2.set_password("password123")
        p2.save()

        p3 = Pelanggan(namaPelanggan="Andi Wijaya", noHp="08771234567", alamat="Jl. Melati No. 5")
        p3.set_password("password123")
        p3.save()

        # 2. Dummy Barang
        b1 = Barang.objects.create(namaBarang="Tenda Plafon 4x6", harga=500000, stok=10, deskripsi="Tenda ukuran standar", ukuran="4x6m")
        b2 = Barang.objects.create(namaBarang="Kursi Futura", harga=5000, stok=200, deskripsi="Kursi besi lipat", ukuran="Standar")
        b3 = Barang.objects.create(namaBarang="Meja Prasmanan", harga=50000, stok=20, deskripsi="Meja panjang kayu", ukuran="2x1m")

        # 3. Dummy Penyewaan & Detail
        # Sewa 1 (Pending)
        s1 = Penyewaan.objects.create(
            idPelanggan=p1, tanggalAcara=timezone.now().date() + timedelta(days=7),
            durasiSewa=2, statusSewa='Pending', alamatPemasangan="Alamat Acara 1",
            totalBayar=1000000, ongkosKirim=50000
        )
        DetailSewa.objects.create(idPenyewaan=s1, idBarang=b1, jumlahBarang=2, subTotal=1000000)

        # Sewa 2 (Confirmed)
        s2 = Penyewaan.objects.create(
            idPelanggan=p2, tanggalAcara=timezone.now().date() + timedelta(days=10),
            durasiSewa=1, statusSewa='Confirmed', alamatPemasangan="Alamat Acara 2",
            totalBayar=250000, ongkosKirim=25000
        )
        DetailSewa.objects.create(idPenyewaan=s2, idBarang=b2, jumlahBarang=50, subTotal=250000)

        # Sewa 3 (Completed)
        s3 = Penyewaan.objects.create(
            idPelanggan=p3, tanggalAcara=timezone.now().date() - timedelta(days=5),
            durasiSewa=1, statusSewa='Completed', alamatPemasangan="Alamat Acara 3",
            totalBayar=100000, ongkosKirim=20000
        )
        DetailSewa.objects.create(idPenyewaan=s3, idBarang=b3, jumlahBarang=2, subTotal=100000)

        self.stdout.write(self.style.SUCCESS('Berhasil mengisi 3 record dummy untuk setiap model!'))