<div align="center">

[English](README.md) · [简体中文](README.zh-CN.md) · Bahasa Indonesia

# Build Your Own Agent

**Pahami cara kerja AI coding agent yang sebenarnya, dengan membangunnya sendiri dari nol.**

9 bab · satu file Python kecil per bab · tanpa framework agent · setiap baris dijelaskan

[![tests](https://github.com/PujiPrastyo/build-your-own-agent/actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

</div>

---

Coding agent terasa seperti sulap: ia membaca kode Anda, menjalankan tes, memperbaiki bug, lalu menjelaskan apa yang ia lakukan.

Itu bukan sulap. **Agent hanyalah sebuah loop:**

```text
        +---------------------------------------------+
        v                                             |
  [ messages ] --> model --> wants a tool? --yes--> run it, append result
                                  |
                                  no
                                  v
                              answer
```

Hanya itu. Semua yang lain (memori, RAG, MCP, izin) adalah sesuatu yang Anda pasang ke loop tersebut.
Repo ini membangunnya langkah demi langkah. Di akhir, Anda bisa membaca kode sumber agent mana pun dan paham apa yang terjadi, atau menulis agent sendiri.

> Isi tiap bab (kode dan README per bab) masih dalam bahasa Inggris. Bahasanya sederhana, dan setiap bab bisa dibaca sekitar 10 menit.

## Daftar bab

| # | Bab | Yang Anda bangun | Baris | Ide utama |
|---|-----|------------------|------:|-----------|
| 1 | [The Loop](01-the-loop/) | Chatbot | ~95 | API tidak punya memori. Percakapan hanyalah list yang Anda kirim ulang. |
| 2 | [Tools](02-tools/) | Agent yang bisa berhitung, membaca file, dan tahu jam | ~180 | `stop_reason == "tool_use"` → jalankan tool → kirim hasilnya → ulangi. |
| 3 | [A Coding Agent](03-coding-agent/) | Coding agent mini: list, read, write, edit, run | ~220 | Edit yang presisi, akses terkunci di folder proyek, dan manusia menyetujui setiap perubahan. |
| 4 | [Memory](04-memory/) | Asisten yang mengingat Anda antar-sesi | ~170 | Jangka pendek = list `messages`. Jangka panjang = file yang ditulis oleh model. |
| 5 | [RAG](05-rag/) | Tanya-jawab atas dokumen Anda sendiri, lengkap dengan sitasi | ~195 | Pencarian BM25 dari nol. Tidak perlu vector database untuk mulai. |
| 6 | [MCP](06-mcp/) | Server *dan* client MCP, tanpa SDK | ~285 | Tool bisa tinggal di program lain. MCP adalah JSON-RPC lewat stdin/stdout. |
| 7 | [Skills](07-skills/) | Agent yang memuat instruksi `SKILL.md` saat dibutuhkan | ~200 | Tunjukkan daftar menu ke model. Muat instruksi lengkapnya hanya saat diperlukan. |
| 8 | [Subagents](08-subagents/) | Agent yang mendelegasikan riset ke agent lain | ~200 | Subagent adalah tool yang menjalankan loop lagi dengan list `messages` baru. |
| 9 | [Context Management](09-context-management/) | Agent yang meringkas riwayatnya sendiri saat terlalu panjang | ~205 | Ukur setiap panggilan. Lewat batas, ganti riwayat dengan ringkasan. |

Setiap bab adalah **satu file mandiri** yang bisa dibaca dari atas ke bawah.
Beberapa potong kode sengaja diulang antar-bab, supaya Anda bisa membuka file mana pun dan langsung paham tanpa melompat ke file lain.

## Mulai cepat

```bash
git clone https://github.com/PujiPrastyo/build-your-own-agent
cd build-your-own-agent
pip install -r requirements.txt

ant auth login          # or: export ANTHROPIC_API_KEY=...
python 01-the-loop/agent.py
```

Contoh-contohnya memakai [Claude](https://platform.claude.com) lewat SDK Python resmi `anthropic`. SDK hanya mengirim request HTTP. **Logika agent-nya (loop, tool, memori, pencarian, MCP) semuanya ditulis di sini, dengan Python biasa.**

Belum punya akses API? Anda tetap bisa membaca semua bab dan menjalankan seluruh tes secara offline:

```bash
python -m unittest discover -s tests -v
```

Tes memutar ulang respons model yang sudah diskrip, jadi gratis. Tes MCP bahkan berbicara dengan server MCP sungguhan.

## Untuk siapa repo ini

- Developer yang memakai Claude Code, Cursor, atau Codex setiap hari dan ingin tahu **apa yang sebenarnya terjadi**.
- Siapa pun yang akan membangun agent di kantor dan ingin memahami bagian-bagiannya sebelum memakai framework.
- Pelajar dan mahasiswa. Kalau Anda bisa membaca loop `for`, Anda bisa mengikuti repo ini.

## Yang bisa Anda jelaskan setelahnya

- Kenapa agent "lupa", dan dua jenis memori yang mengatasinya
- Seperti apa sebenarnya sebuah tool call di jaringan, dan bagaimana tool call paralel dikembalikan
- Kenapa coding agent yang baik *mengedit* file alih-alih menulis ulang seluruhnya
- Cara kerja permintaan izin, dan di mana meletakkannya
- Kapan RAG lebih baik daripada menempelkan semuanya ke prompt, dan bagaimana pemeringkatan bekerja
- Apa itu MCP tanpa bahasa pemasaran, dan cara menulis server-nya dalam ~100 baris
- Apa itu skill, dan bagaimana agent bisa punya 50 skill tanpa prompt raksasa
- Apa itu subagent, dan kapan mendelegasikan tugas sepadan dengan panggilan model tambahannya
- Apa yang terjadi saat percakapan terlalu panjang, dan bagaimana compaction mengatasinya

## Roadmap: bantu tulis bab berikutnya

| Bab | Status |
|---|---|
| 10: Evals (bagaimana tahu agent Anda makin baik?) | 🔜 berikutnya |
| 11: Sandboxing (menjalankan perintah yang tidak tepercaya dengan aman) | 💡 direncanakan |
| Port: TypeScript · Go · Rust | 🙋 terbuka untuk kontributor |

Ingin ikut menulis? Baca [CONTRIBUTING.md](CONTRIBUTING.md). Bab baru, port, terjemahan, dan perbaikan semuanya diterima.

## Tanya jawab

**Kenapa tidak pakai LangChain atau framework agent lain?**
Framework sangat berguna setelah Anda tahu apa yang dikerjakannya untuk Anda. Repo ini adalah bagian "tahu"-nya. Setelah bab 3, Anda akan mengenali inti dari setiap framework.

**Kenapa tidak pakai tool runner bawaan SDK?**
Alasannya sama. SDK bisa menjalankan loop untuk Anda (`client.beta.messages.tool_runner`). Pakailah di kode produksi, setelah Anda menulis loop-nya sendiri di sini.

**Apakah bab 3 aman dijalankan?**
Bab 3 selalu bertanya sebelum menulis, mengedit, atau menjalankan perintah, dan menolak path di luar folder tempat Anda menjalankannya. Meski begitu, jalankan di folder percobaan, jangan di folder home Anda.

**Berapa biaya untuk mencobanya?**
Beberapa giliran chat per bab. Tesnya gratis.

**Muncul pesan "Not signed in" atau "No API credits left".**
Jalankan `ant auth login` (atau set `ANTHROPIC_API_KEY`). Pemakaian API ditagihkan ke organisasi Claude Console Anda, terpisah dari langganan claude.ai, jadi organisasi itu perlu punya kredit: [platform.claude.com/buy_credits](https://platform.claude.com/buy_credits).

## Lisensi

MIT. Silakan pakai, fork, dan gunakan untuk mengajar.

Kalau repo ini membantu Anda memahami agent, beri ⭐ supaya orang lain juga bisa menemukannya.
