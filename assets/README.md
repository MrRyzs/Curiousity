# Panduan aset

Semua path aset ditulis di file JSON pada folder `data/` (kecuali `assets/senjata/boomerang.png` yang dipakai langsung oleh `senjata/boomerang.py`). Mengganti gambar cukup dengan menimpa file yang sama, atau menaruh file baru lalu mengubah path-nya di JSON.

## Struktur

```
assets/
├── karakter/            riela.png, jack.png, test.png
├── musuh/               slime.png, orc.png
├── boss/
│   └── frogger/         idle, move, hurt, tongue, spit, heal (.png)
├── summon/              skeleton.png
├── senjata/             boomerang.png
├── sfx/                 kena_hit, ngehit_musuh, summon, swing (.mp3)
└── ui/
    ├── levelup/         kartu, kartu_terpilih, bingkai_terpilih, plat_ikon, latar (.png)
    ├── ikon_upgrade/    satu ikon per upgrade (.png)
    └── font/            (opsional) levelup.ttf
```

Aturan penamaan: huruf kecil, tanpa spasi, tanpa awalan nama objek (boss Frogger memakai `boss/frogger/idle.png`, bukan `frogger_idle.png`). Boss atau karakter baru mendapat folder/berkas sendiri di tempat yang sesuai.

## Kartu level up

Semua gambar di `ui/levelup/` adalah PNG biasa yang bisa diedit di editor gambar apa pun. Teks (nomor, kategori, nama, deskripsi, pip level) digambar oleh game **di atas** gambar, jadi area teks sebaiknya dibiarkan polos. Lihat `ui/levelup/_panduan_tata_letak.png` untuk letak tiap bagian (file ini tidak dipakai game).

| File | Ukuran | Fungsi |
| --- | --- | --- |
| `kartu.png` | 340 x 300 | Latar kartu biasa. Ukuran kartu di layar mengikuti ukuran file ini. |
| `kartu_terpilih.png` | sama dengan kartu | Latar kartu yang sedang disorot. |
| `bingkai_terpilih.png` | sama dengan kartu | Bingkai putih transparan di atas kartu terpilih. Game mewarnainya dengan `warna` upgrade, jadi gambar dalam warna putih. |
| `plat_ikon.png` | 54 x 54 | Kotak di belakang ikon. |
| `latar.png` | 1200 x 675 | Lapisan gelap di atas permainan saat memilih upgrade. Boleh semi-transparan. |
| `ikon_upgrade/*.png` | 48 x 48 (bebas) | Ikon upgrade, otomatis dipas ke dalam plat ikon. |

Ukuran lain juga boleh: posisi teks akan menyesuaikan secara proporsional, hanya hasilnya paling pas jika perbandingan lebar-tinggi kartu mirip 340:300.

Kartu khusus untuk satu upgrade: tambahkan `"kartu"` dan/atau `"kartu_terpilih"` (path PNG) pada entri upgrade itu di `data/upgrades.json`. Kalau tidak ada, dipakai gambar umum di atas.

Kalau sebuah file gambar hilang, game tidak error: kartu digambar dengan bentuk sederhana sebagai cadangan.

Font kartu bisa diganti dengan menaruh file `ui/font/levelup.ttf`. Tanpa file itu, game memakai Segoe UI (Windows) atau font bawaan pygame.

## Sprite karakter, musuh, boss

Ukuran frame, baris, jumlah frame, dan fps diatur di bagian `sprite` pada JSON masing-masing (lihat README utama).

## Latar (background)

| File | Ukuran | Fungsi |
| --- | --- | --- |
| `ui/menu/latar.png` | 1200 x 675 | Latar semua menu (utama, pilih karakter/mode, settings, pause, game over, stage clear). Otomatis diskalakan jika ukuran kanvas berbeda. |
| `arena/battle.png` | 512 x 512 (seamless) | Lantai arena saat battle. Diulang tanpa batas dan bergeser mengikuti kamera. |
| `arena/boss.png` | 512 x 512 (seamless) | Lantai arena saat boss muncul; kembali ke `battle.png` setelah boss kalah. |

Tile arena harus seamless (tepi kiri nyambung ke kanan, atas ke bawah). Ukuran tile bebas. Jika file hilang, game memakai warna polos `tema.LATAR`.
