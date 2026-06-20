# 🎬 Subtitle Sync

`.srt` altyazı dosyalarının zamanlamasını düzelten komut satırı aracı.
Bir filmin altyazısı videodan erken/geç kalıyorsa, ya da farklı bir
frame rate'ten (23.976fps, 25fps, 29.97fps) dönüştürülmüş bir
kaynaktan geliyorsa bu araçla düzeltebilirsiniz.

## Özellikler

- ⏱️ `shift` — Tüm zamanlamayı sabit bir miktar ileri/geri kaydırma
- ⚡ `speed` — Frame rate uyumsuzluğu için hız faktörü uygulama
- 🎯 `sync` — İki referans noktası vererek otomatik doğrusal düzeltme
  (baştan ve sondan farklı miktarda kaymış altyazılar için en isabetli yöntem)
- ℹ️ `info` — Altyazı dosyası hakkında özet bilgi

## Kurulum

Sadece Python standart kütüphanesi kullanılır, kurulum gerekmez.

## Kullanım

```bash
# Altyazı 2.5 saniye geç kalıyorsa, ileri kaydır
python subtitle_sync.py shift altyazi.srt --seconds 2.5 --output duzeltilmis.srt

# Altyazı erken geliyorsa, negatif değer ile geri al
python subtitle_sync.py shift altyazi.srt --seconds -1.2

# Frame rate dönüşümü (23.976fps kaynaktan 25fps için)
python subtitle_sync.py speed altyazi.srt --factor 1.04167

# İlk ve son satırın gerçekte ne zaman olması gerektiğini biliyorsanız
python subtitle_sync.py sync altyazi.srt \
  --first-line "00:01:23,000" --last-line "01:32:10,500" \
  --output duzeltilmis.srt

# Dosya hakkında bilgi
python subtitle_sync.py info altyazi.srt
```

| Komut | Açıklama |
|---|---|
| `shift --seconds <n>` | Sabit miktar kaydır (negatif = erken al) |
| `speed --factor <n>` | Hız faktörüyle ölçekle |
| `sync --first-line <t> --last-line <t>` | İki nokta ile otomatik düzelt |
| `info` | Dosya özeti göster |

## Hangi komutu kullanmalıyım?

- **Altyazı baştan sona aynı miktarda kaymışsa** (örn. her satır 3 saniye
  geç) → `shift` kullanın.
- **Altyazı başta doğru ama gittikçe daha çok kayıyorsa** (frame rate
  uyumsuzluğu) → `speed` kullanın.
- **Hem başta hem sonda farklı miktarda kayma varsa** ve videoda iki
  güvenilir referans nokta biliyorsanız (örn. "ilk konuşma 1:23'te
  başlamalı, son sahne 1:32:10'da bitmeli") → `sync` en isabetli
  sonucu verir, çünkü hem kaydırma hem ölçeklemeyi aynı anda hesaplar.

## Lisans

MIT


---

> Made in [discord.gg/codeshare](https://discord.gg/codeshare) · [astra-dev.com.tr](https://astra-dev.com.tr)
