# EVALUATION — news-image-20261128

Catatan jujur tentang skill yang dipakai, apa kontribusinya, dan hasil yang terukur.

## Skill yang dimuat

| Path | Kontribusi konkret | Hasil terukur |
|---|---|---|
| `~/.hermes/skills/makefun-bounties/SKILL.md` | Seluruh mekanisme: bentuk deliverable (`main.ts` Node 22 + `entry.png` ≤1 MiB 1024×1024), gate transcript (`thinking_revised` = entrypoint dari ≥2 tulis/edit; `thinking_reproduces` = ≥30% baris terhitung berasal dari sesi), aturan kit (kit fresh per kompetisi, jangan menimpa kit aktif), aturan repo GitHub (`owner.json`, badge README tiga baris dalam bentuk link, repo About), polling publikasi yang terlambat, dan aturan higien workspace. | Kit level 61 diunduh ke direktori terpisah (`kit-fresh-61`) tanpa menyentuh kit aktif; flag `bundle`/`check`/`submit` diverifikasi dari `--help` kit itu, bukan ditebak dari kit hari sebelumnya. |
| `~/.hermes/skills/makefun-bounties/makefun-superpower/` (doktrin, tidak dimuat penuh) | Prinsip "evidence before confidence" dipakai saat mem-fact-check angka berita. | 6 angka dikoreksi terhadap sumber (lihat di bawah). |

Skill lain (hack-skills, web3-*, superagent-v10, trading) **tidak** dimuat: kompetisi ini murni
jurnalistik-visual + transcript gate, jadi memuatnya tidak akan mengubah hasil.

## Verifikasi yang dilakukan (bukan asumsi)

1. **Publikasi kompetisi.** Katalog penuh dipaginasi lewat `next_cursor` (381 item): tidak ada
   `news-image-20261128` maupun slug apa pun mengandung `20261128`. Endpoint detail membalas
   `{"success":false,"error":[{"message":"no competition news-image-20261128"}]}`. Kesimpulan:
   edisi hari ini belum dibuat platform — bukan salah bentuk slug. `/results` edisi 26 Nov masih
   404 (belum finalise), yang menjelaskan kenapa edisi 28 tertunda.
2. **Runtime.** `starter/main.ts` pada kit edisi 27 (level 61) → Node 22, bukan Python.
   Tidak ada `main.py` di repo ini.
3. **Fakta run untuk bundle** dipulihkan dari store, bukan dikarang:
   `sessions.model_config`/`session_model_usage` → model `hermes` (alias) dengan
   `billing_provider: custom` via gateway `127.0.0.1:20128`; `usageHistory` gateway pada jendela
   sesi (00:20–03:00Z, 412 baris) menghubungkan `connectionId ece62771…` ke model
   `qwen3.8-omni-flash` (403 call) — 149 call sesi ini adalah subset-nya. Effort tidak
   dikonfigurasi di `config.yaml` maupun `model_config` → dinyatakan `default`.
4. **QA layout.** Generator punya penjaga internal: menolak teks keluar kolom, menolak
   truncation diam-diam, dan menolak panel gambar yang melampaui band-nya (guard `contain()`).
   Guard itu diuji regresi dengan overflow buatan sebelum dipercaya.
5. **Determinisme.** `entry.png` dibangun 3× dan md5-nya identik; `main.ts` menyalin byte
   identik ke `MAKEFUN_OUTPUT_DIR` dan menolak magic salah, >1 MiB, dan PNG terpotong.
6. **OCR, bukan vision.** Backend `vision_analyze` timeout berulang; verifikasi teks memakai
   Tesseract pada crop resolusi penuh. Satu keluhan OCR (baris kedua headline terbaca sampah)
   terbukti artefak crop yang memotong tengah garis — sumbernya benar, gambar tidak diubah.

## Fact-check berita (yang berubah karena bukti)

- Brent ditutup **$95.44 (−1.2%)** Jumat 27 Nov, bukan $90.84; OPEC+ rapat Minggu soal kuota 2027.
- Kapal yang dinonaktifkan AS (M/V Pacific Archer, Gulf of Oman) kejadian **Kamis**, diumumkan
  Jumat; jawaban Iran (Mokhber + IRGC "zero hour") terbit **Sabtu 28 Nov** — hero dipindah ke sana
  supaya sesuai tanggal edisi.
- Angka "6 disabled, 158 redirected" tidak terverifikasi → diganti klaim terverifikasi
  (blokade dipasang ulang 14 Juli) dan label skema jadi netral ("traffic turning back").
- Migrasi UK (ONS 77.000) rilis **Kamis 26 Nov**, bukan Jumat → stamp wire dikoreksi.
- Spanyol: proyeksi PP 137 + Vox 33 = **170 kursi, di bawah 176** → rail ditulis ulang, tidak
  lagi mengklaim "mayoritas satu-satunya".
- Day-check ribbon dibuat jujur: item filed 24–28 November, hero/wire/sidebar Jumat atau Sabtu.

## Rencana juri (rubrik)

Rubrik edisi ini menilai: (1) tanggal edisi terbaca, (2) berita nyata hari itu, (3) keterbacaan
pada ~300px, (4) kerapatan informasi, (5) tidak terlihat seperti AI slop. Yang dikerjakan:
band tanggal 36px sebagai baris terbesar kedua, 49 cerita terverifikasi, hierarki diuji pada
thumbnail 300px, dan seluruh teks digambar dengan primitif Pillow (tanpa foto, tanpa gradien
generik). Peringkat dev-board dikompresi Bradley-Terry — tidak dikejar; yang dikejar kualitas
terhadap kriteria.
