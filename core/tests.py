from django.test import TestCase
from decimal import Decimal
from .models import Pelanggan, Barang, Penyewaan, DetailSewa

class PaymentCalculationTest(TestCase):
    def setUp(self):
        # Create a customer
        self.pelanggan = Pelanggan.objects.create(
            namaPelanggan="Test Customer",
            noHp="081234567890",
        )
        self.pelanggan.set_password("testpass")
        self.pelanggan.save()
        
        # Create some products
        self.barang1 = Barang.objects.create(
            namaBarang="Test Product 1",
            harga=Decimal('100000'),  # 100,000
            stok=10,
            deskripsi="Test product 1",
            ukuran="Large"
        )
        
        self.barang2 = Barang.objects.create(
            namaBarang="Test Product 2",
            harga=Decimal('50000'),   # 50,000
            stok=5,
            deskripsi="Test product 2",
            ukuran="Medium"
        )
    
    def test_total_payment_calculation(self):
        """Test that total payment is correctly calculated as daily rate × duration"""
        # Create a rental
        penyewaan = Penyewaan.objects.create(
            idPelanggan=self.pelanggan,
            tanggalAcara="2025-12-20",
            durasiSewa=3,  # 3 days
            alamatPemasangan="Test Address",
            tanggalPembongkaran="2025-12-23",
            statusSewa="Pending",
            totalBayar=None  # Will be calculated
        )
        
        # Create rental details
        detail1 = DetailSewa.objects.create(
            idPenyewaan=penyewaan,
            idBarang=self.barang1,
            jumlahBarang=2,  # 2 units of barang1
            jumlahRusak=0,   # No damaged items
            jumlahHilang=0   # No lost items
        )
        
        detail2 = DetailSewa.objects.create(
            idPenyewaan=penyewaan,
            idBarang=self.barang2,
            jumlahBarang=1,  # 1 unit of barang2
            jumlahRusak=0,   # No damaged items
            jumlahHilang=0   # No lost items
        )
        
        # Calculate expected total:
        # Daily total = (100,000 × 2) + (50,000 × 1) = 200,000 + 50,000 = 250,000
        # Total for 3 days = 250,000 × 3 = 750,000
        
        expected_daily = Decimal('250000')  # 200,000 + 50,000
        expected_total = expected_daily * 3  # 750,000
        
        # Check individual subtotals
        self.assertEqual(detail1.subTotal, Decimal('200000'))  # 100,000 × 2
        self.assertEqual(detail2.subTotal, Decimal('50000'))   # 50,000 × 1
        
        # Recalculate total in admin (simulate what happens in admin interface)
        from django.contrib.admin.sites import AdminSite
        from .admin import PenyewaanAdmin
        
        admin = PenyewaanAdmin(Penyewaan, AdminSite())
        admin.calculate_total_bayar(penyewaan)
        
        # Refresh from database
        penyewaan.refresh_from_db()
        
        # Check that total payment is correctly calculated
        self.assertEqual(penyewaan.totalBayar, expected_total)
        self.assertEqual(penyewaan.totalBayar, Decimal('750000'))