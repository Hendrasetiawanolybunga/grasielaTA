# core/filters.py
import django_filters
from .models import Penyewaan, DetailSewa, Pelanggan
from django import forms

class PenyewaanFilter(django_filters.FilterSet):
    # Filter Status
    statusSewa = django_filters.ChoiceFilter(
        choices=Penyewaan.statusSewa.field.choices,
        empty_label="Semua Status",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    # Filter Rentang Tanggal Pesan
    tanggalPesan__gte = django_filters.DateFilter(
        field_name='tanggalPesan', 
        lookup_expr='gte', 
        label='Dari Tanggal',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    tanggalPesan__lte = django_filters.DateFilter(
        field_name='tanggalPesan', 
        lookup_expr='lte', 
        label='Sampai Tanggal',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )

    class Meta:
        model = Penyewaan
        fields = ['statusSewa', 'tanggalPesan__gte', 'tanggalPesan__lte']


class KeuanganFilter(django_filters.FilterSet):
    # Keuangan hanya menghitung Penyewaan yang statusnya Completed
    # Filter Rentang Tanggal Pesan
    tanggalPesan__gte = django_filters.DateFilter(
        field_name='tanggalPesan', 
        lookup_expr='gte', 
        label='Dari Tanggal',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    tanggalPesan__lte = django_filters.DateFilter(
        field_name='tanggalPesan', 
        lookup_expr='lte', 
        label='Sampai Tanggal',
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    
    # Filter by month
    tanggalPesan__year = django_filters.NumberFilter(
        field_name='tanggalPesan',
        lookup_expr='year',
        label='Tahun',
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'YYYY'})
    )
    
    tanggalPesan__month = django_filters.ChoiceFilter(
        field_name='tanggalPesan',
        lookup_expr='month',
        choices=[(i, month) for i, month in enumerate([
            'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
            'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
        ], 1)],
        empty_label="Pilih Bulan",
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Penyewaan
        fields = ['tanggalPesan__gte', 'tanggalPesan__lte', 'tanggalPesan__year', 'tanggalPesan__month']


class DetailBarangFilter(django_filters.FilterSet):
    # Filter for damaged items (jumlahRusak > 0)
    rusak = django_filters.BooleanFilter(
        method='filter_rusak',
        label='Barang Rusak',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    # Filter for lost items (jumlahHilang > 0)
    hilang = django_filters.BooleanFilter(
        method='filter_hilang',
        label='Barang Hilang',
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    def filter_rusak(self, queryset, name, value):
        if value:
            return queryset.filter(jumlahRusak__gt=0)
        return queryset
    
    def filter_hilang(self, queryset, name, value):
        if value:
            return queryset.filter(jumlahHilang__gt=0)
        return queryset

    class Meta:
        model = DetailSewa
        fields = ['rusak', 'hilang']
