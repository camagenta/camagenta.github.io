# camagenta.github.io

Portofolio + blog — Hugo + tema [Blowfish](https://blowfish.page), dideploy otomatis lewat GitHub Actions.

## Menjalankan lokal
```bash
git clone --recurse-submodules https://github.com/camagenta/camagenta.github.io.git
hugo server -D          # buka http://localhost:1313 (-D = tampilkan draft)
```

## Menulis
```bash
hugo new content tulisan/2026-12-07-judul-tulisan/index.md
```
Ubah `draft: false` lalu push ke `master` → situs ter-update dalam ±1 menit.

## Impor dari LinkedIn
Lihat petunjuk di `scripts/linkedin_to_hugo.py`. Ringkasnya:
```bash
python3 scripts/linkedin_to_hugo.py ~/Downloads/linkedin-export/Shares.csv
```

## Struktur
- `config/_default/` — konfigurasi (profil, menu, tampilan)
- `content/tulisan/` — blog
- `content/proyek/` — portofolio
- `content/tentang.md` — halaman tentang
